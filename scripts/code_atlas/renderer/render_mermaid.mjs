#!/usr/bin/env node
/**
 * Batch Mermaid -> SVG/JPG/PNG renderer using headless Chrome over CDP.
 * Zero external JS dependencies beyond Node 24 built-in WebSocket + mermaid.min.js.
 */

import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const HARNESS_URL = pathToFileURL(path.join(__dirname, "harness.html")).href;
const CHROME_BIN = process.env.CHROME_BIN || "/usr/bin/google-chrome";

class CdpClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.nextId = 1;
    this.pending = new Map();
  }

  async connect() {

    // Wait for WebSocket open handshake before wiring response dispatch
    await new Promise((resolve, reject) => {
      this.ws.addEventListener("open", resolve, { once: true });
      this.ws.addEventListener("error", (err) => reject(new Error(String(err.message || err))), {
        once: true,
      });
    });

    // Correlate incoming CDP responses back to pending request promises by id
    this.ws.addEventListener("message", (event) => {
      const msg = JSON.parse(String(event.data));
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) {
          reject(new Error(`CDP error (${msg.error.code}): ${msg.error.message}`));
        } else {
          resolve(msg.result);
        }
      }
    });
  }

  send(method, params = {}, sessionId = undefined) {

    // Assign monotonically increasing message id and attach optional target session
    const id = this.nextId++;
    const payload = { id, method, params };
    if (sessionId) {
      payload.sessionId = sessionId;
    }

    // Register resolver callback and dispatch serialized CDP command
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify(payload));
    });
  }

  close() {
    try {
      this.ws.close();
    } catch {

      // Ignore close errors during teardown.
    }
  }
}

function launchChrome(userDataDir) {

  // Spawn headless Chrome with ephemeral debugging port and isolated profile directory
  const args = [
    "--headless=new",
    "--no-sandbox",
    "--disable-gpu",
    "--disable-dev-shm-usage",
    "--remote-debugging-port=0",
    `--user-data-dir=${userDataDir}`,
    "about:blank",
  ];
  const proc = spawn(CHROME_BIN, args, { stdio: ["ignore", "ignore", "pipe"] });

  // Watch stderr for the DevTools WebSocket endpoint with a hard startup timeout
  const wsUrlPromise = new Promise((resolve, reject) => {
    let stderr = "";
    const timer = setTimeout(() => {
      reject(new Error(`Timed out waiting for Chrome DevTools WebSocket. Stderr:\n${stderr}`));
    }, 15000);
    proc.stderr.on("data", (chunk) => {
      stderr += String(chunk);
      const match = stderr.match(/DevTools listening on (ws:\/\/[^\s]+)/);
      if (match) {
        clearTimeout(timer);
        resolve(match[1]);
      }
    });
    proc.on("exit", (code) => {
      clearTimeout(timer);
      reject(new Error(`Chrome exited prematurely with code ${code}. Stderr:\n${stderr}`));
    });
  });
  return { proc, wsUrlPromise };
}

function ensureParentDir(filePath) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
}

async function waitForHarnessReady(cdp, sessionId) {

  // Poll harness page until window.renderDiagram is registered or timeout expires
  const deadline = Date.now() + 15000;
  while (Date.now() < deadline) {
    const res = await cdp.send(
      "Runtime.evaluate",
      {
        expression: "typeof window.renderDiagram === 'function'",
        returnByValue: true,
      },
      sessionId,
    );
    if (res.result && res.result.value === true) {
      return;
    }
    await new Promise((r) => setTimeout(r, 100));
  }
  throw new Error("Timed out waiting for Mermaid harness to initialize");
}

async function main() {

  // Load and validate job manifest path from CLI arguments
  const manifestPath = process.argv[2];
  if (!manifestPath) {
    console.error("Usage: node render_mermaid.mjs <manifest.json>");
    process.exit(2);
  }
  const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf-8"));
  const jobs = manifest.jobs || [];
  if (jobs.length === 0) {
    console.log(JSON.stringify({ rendered: 0, failed: [] }));
    return;
  }

  // Launch isolated headless Chrome instance for the entire rendering batch
  const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), "scx-code-atlas-chrome-"));
  const { proc, wsUrlPromise } = launchChrome(tempDir);
  let cdp = null;
  const failed = [];
  let rendered = 0;

  try {

    // Connect CDP client, open local harness page, and wait for Mermaid initialization
    const wsUrl = await wsUrlPromise;
    cdp = new CdpClient(wsUrl);
    await cdp.connect();

    const { targetId } = await cdp.send("Target.createTarget", { url: HARNESS_URL });
    const { sessionId } = await cdp.send("Target.attachToTarget", {
      targetId,
      flatten: true,
    });

    await cdp.send("Page.enable", {}, sessionId);
    await cdp.send("Runtime.enable", {}, sessionId);
    await waitForHarnessReady(cdp, sessionId);

    // Execute each diagram job sequentially inside the warm browser session
    for (const job of jobs) {
      try {

        // Render Mermaid markup to SVG inside the blueprint harness frame
        const expr = `window.renderDiagram(${JSON.stringify(job.id)}, ${JSON.stringify(job.code)}, ${JSON.stringify(job.title || "")}, ${JSON.stringify(job.subtitle || "")})`;
        const evalRes = await cdp.send(
          "Runtime.evaluate",
          {
            expression: expr,
            awaitPromise: true,
            returnByValue: true,
          },
          sessionId,
        );
        if (evalRes.exceptionDetails) {
          const desc =
            evalRes.exceptionDetails.exception?.description ||
            evalRes.exceptionDetails.text ||
            "Unknown Mermaid render error";
          throw new Error(desc);
        }
        const { svg, width, height } = evalRes.result.value;

        // Write raw vector SVG output when requested
        if (job.svg) {
          ensureParentDir(job.svg);
          fs.writeFileSync(job.svg, svg, "utf-8");
        }

        // Resize viewport to full blueprint frame bounds and capture raster JPG/PNG
        if (job.jpg || job.png) {
          const vpWidth = Math.min(14000, Math.max(100, Math.ceil(width + 16)));
          const vpHeight = Math.min(14000, Math.max(100, Math.ceil(height + 16)));
          const scale = Math.max(vpWidth, vpHeight) * 2 <= 12000 ? 2 : 1;

          await cdp.send(
            "Emulation.setDeviceMetricsOverride",
            {
              width: vpWidth,
              height: vpHeight,
              deviceScaleFactor: scale,
              mobile: false,
            },
            sessionId,
          );

          const clip = { x: 0, y: 0, width: vpWidth, height: vpHeight, scale: 1 };

          if (job.jpg) {
            const shot = await cdp.send(
              "Page.captureScreenshot",
              { format: "jpeg", quality: 92, clip },
              sessionId,
            );
            ensureParentDir(job.jpg);
            fs.writeFileSync(job.jpg, Buffer.from(shot.data, "base64"));
          }

          if (job.png) {
            const shot = await cdp.send(
              "Page.captureScreenshot",
              { format: "png", clip },
              sessionId,
            );
            ensureParentDir(job.png);
            fs.writeFileSync(job.png, Buffer.from(shot.data, "base64"));
          }
        }
        rendered += 1;
      } catch (err) {
        failed.push({ id: job.id, error: String(err.message || err) });
      }
    }
  } finally {

    // Gracefully terminate Chrome (escalating to SIGKILL) and remove temp profile dir
    if (cdp) {
      cdp.close();
    }
    proc.kill("SIGTERM");
    await new Promise((resolve) => {
      const killTimer = setTimeout(() => {
        try {
          proc.kill("SIGKILL");
        } catch {

          // Already exited.
        }
        resolve();
      }, 2000);
      proc.once("exit", () => {
        clearTimeout(killTimer);
        resolve();
      });
    });
    fs.rmSync(tempDir, { recursive: true, force: true });
  }

  // Emit structured JSON batch summary and fail exit code if any diagram failed
  console.log(JSON.stringify({ rendered, failed }));
  if (failed.length > 0) {
    process.exit(1);
  }
}

main().catch((err) => {
  console.error(JSON.stringify({ rendered: 0, failed: [{ id: "fatal", error: String(err) }] }));
  process.exit(1);
});
