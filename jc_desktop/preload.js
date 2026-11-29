// Preload script — the only bridge between the sandboxed renderer and the
// main process. contextIsolation is on and nodeIntegration is off (see
// main.js), so the renderer has no access to Node or Electron internals
// at all except this deliberately narrow surface.
const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("jc", {
  checkHealth: () => ipcRenderer.invoke("jc:health"),
  login: (email, password) => ipcRenderer.invoke("jc:login", { email, password }),
  getRuntimeConfig: (token) => ipcRenderer.invoke("jc:runtime-config", { token }),
});
