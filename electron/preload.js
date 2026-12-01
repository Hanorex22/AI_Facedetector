/**
 * AI Spectacle Advisor - Electron Preload Script
 * Secure bridge exposing desktop capabilities to renderer.
 */

const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("desktopApp", {
  isDesktop: true,
  platform: process.platform,
  version: "1.0.0",
  sendNotification: (title, body) => {
    ipcRenderer.send("desktop:notify", { title, body });
  },
  openExternal: (url) => {
    ipcRenderer.send("desktop:open-external", url);
  }
});
