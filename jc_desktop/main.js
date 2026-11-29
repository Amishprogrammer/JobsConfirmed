// JobsConfirmed desktop shell — Electron main process.
//
// Phase 0 scope (see the desktop-app plan's "Desktop shell" + "Phased
// rollout" sections): a secure shell wired to the REAL backend for health
// + login, proving out the architecture the later phases build on:
//   - The renderer never talks to the internet directly. It is sandboxed,
//     has no Node integration, and reaches the backend only by asking this
//     main process over IPC — this process is the only thing that ever
//     makes an HTTP request. That's a deliberate security boundary, not
//     an accident of how this was first written.
//   - The Python automation sidecar and the bundled Ollama/gemma4 runtime
//     (see "Bundling gemma4 into the installer") are NOT started here yet
//     — jc_scripts' apply engine still needs to be refactored into a
//     callable service and compiled (Nuitka) before this process has
//     anything to spawn and supervise. That's the next slice of work, not
//     something stubbed out with fake success responses here.
//   - Auto-update (electron-updater), license/device-binding checks, and
//     code signing/notarization are later phases too — see "Updates and
//     distribution" and "Licensing and a kill switch".

const { app, BrowserWindow, ipcMain, shell } = require("electron");
const path = require("node:path");

// Overridable for local dev against a non-default port; defaults to what
// jc_backend/.env's BASE_URL already uses.
const API_BASE_URL = process.env.JC_API_BASE_URL || "http://localhost:5000";

let mainWindow = null;

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1000,
    height: 720,
    title: "JobsConfirmed",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      webviewTag: false,
      spellcheck: false,
    },
  });

  mainWindow.setMenuBarVisibility(false);
  mainWindow.loadFile(path.join(__dirname, "renderer", "index.html"));

  // The renderer only ever loads our own local file — never let it (or a
  // compromised/malicious page reached via a bug) navigate this window
  // somewhere else. External links open in the user's real browser instead.
  mainWindow.webContents.on("will-navigate", (event, url) => {
    if (!url.startsWith("file://")) {
      event.preventDefault();
      shell.openExternal(url);
    }
  });
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url);
    return { action: "deny" };
  });
}

app.whenReady().then(createWindow);

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});

app.on("activate", () => {
  if (BrowserWindow.getAllWindows().length === 0) createWindow();
});

// ---------------------------------------------------------------------
// IPC handlers — the ONLY place in this app that makes a network call.
// The renderer asks for these by name via preload.js's window.jc API; it
// never sees API_BASE_URL, fetch, or the backend's response format
// directly, so a bug or future third-party renderer code can't be
// tricked into calling something else with the user's credentials.
// ---------------------------------------------------------------------

ipcMain.handle("jc:health", async () => {
  try {
    const res = await fetch(`${API_BASE_URL}/health`, { signal: AbortSignal.timeout(5000) });
    const body = await res.json().catch(() => ({}));
    return { ok: res.ok, status: res.status, body };
  } catch (error) {
    return { ok: false, status: 0, error: error.message };
  }
});

ipcMain.handle("jc:login", async (_event, { email, password }) => {
  try {
    // The backend's decodeClientPassword() expects base64, not plaintext
    // (see jc_backend/controllers/authController.js) — that quirk stays
    // contained here, in the one place that talks to the network, rather
    // than leaking into the renderer or being something a future caller
    // of window.jc.login() needs to know about.
    const encodedPassword = Buffer.from(String(password), "utf-8").toString("base64");

    const res = await fetch(`${API_BASE_URL}/api/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password: encodedPassword }),
      signal: AbortSignal.timeout(10000),
    });
    const body = await res.json().catch(() => ({}));
    return { ok: res.ok, status: res.status, body };
  } catch (error) {
    return { ok: false, status: 0, error: error.message };
  }
});

ipcMain.handle("jc:runtime-config", async (_event, { token }) => {
  try {
    const res = await fetch(`${API_BASE_URL}/api/client/runtime-config`, {
      headers: { Authorization: `Bearer ${token}` },
      signal: AbortSignal.timeout(10000),
    });
    const body = await res.json().catch(() => ({}));
    return { ok: res.ok, status: res.status, body };
  } catch (error) {
    return { ok: false, status: 0, error: error.message };
  }
});
