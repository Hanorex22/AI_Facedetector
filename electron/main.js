/**
 * AI Spectacle Advisor - Electron Desktop Main Process
 * Manages native window, auto-spawns Python backend & Next.js frontend,
 * and handles clean lifecycle termination.
 */

const { app, BrowserWindow, shell, ipcMain, Menu } = require("electron");
const path = require("path");
const http = require("http");
const { spawn, exec } = require("child_process");

let mainWindow = null;
let splashWindow = null;
let backendProcess = null;
let frontendProcess = null;

const BACKEND_PORT = 8000;
const FRONTEND_PORT = 3000;
const ROOT_DIR = path.resolve(__dirname, "..");
const FRONTEND_DIR = path.join(ROOT_DIR, "frontend");

/** Check if HTTP endpoint is responding */
function checkPort(port, path = "/") {
  return new Promise((resolve) => {
    const req = http.get({ host: "127.0.0.1", port, path, timeout: 1500 }, (res) => {
      resolve(res.statusCode >= 200 && res.statusCode < 500);
    });
    req.on("error", () => resolve(false));
    req.on("timeout", () => {
      req.destroy();
      resolve(false);
    });
  });
}

/** Wait until port is ready */
async function waitForPort(port, path = "/", maxRetries = 40, delayMs = 600) {
  for (let i = 0; i < maxRetries; i++) {
    const ok = await checkPort(port, path);
    if (ok) return true;
    await new Promise((r) => setTimeout(r, delayMs));
  }
  return false;
}

/** Start the Python FastAPI backend */
async function startBackend() {
  const isAlreadyRunning = await checkPort(BACKEND_PORT, "/health");
  if (isAlreadyRunning) {
    console.log(`[Desktop] Backend already running on port ${BACKEND_PORT}`);
    return;
  }

  console.log(`[Desktop] Spawning Python backend on port ${BACKEND_PORT}...`);
  // Try venv python first, then system python
  const venvPython = process.platform === "win32"
    ? path.join(ROOT_DIR, "backend", "venv", "Scripts", "python.exe")
    : path.join(ROOT_DIR, "backend", "venv", "bin", "python");

  const pythonCmd = require("fs").existsSync(venvPython) ? venvPython : "python";

  backendProcess = spawn(pythonCmd, ["-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", String(BACKEND_PORT)], {
    cwd: ROOT_DIR,
    env: { ...process.env, PYTHONUNBUFFERED: "1" },
    shell: true,
  });

  backendProcess.stdout?.on("data", (data) => console.log(`[Backend] ${data}`));
  backendProcess.stderr?.on("data", (data) => console.warn(`[Backend Err] ${data}`));
  backendProcess.on("exit", (code) => console.log(`[Backend] Exited with code ${code}`));
}

/** Start Next.js frontend if not running */
async function startFrontend() {
  const isAlreadyRunning = await checkPort(FRONTEND_PORT, "/");
  if (isAlreadyRunning) {
    console.log(`[Desktop] Frontend already running on port ${FRONTEND_PORT}`);
    return;
  }

  console.log(`[Desktop] Spawning Next.js frontend on port ${FRONTEND_PORT}...`);
  const npmCmd = process.platform === "win32" ? "npm.cmd" : "npm";
  frontendProcess = spawn(npmCmd, ["run", "dev"], {
    cwd: FRONTEND_DIR,
    shell: true,
  });

  frontendProcess.stdout?.on("data", (data) => console.log(`[Frontend] ${data}`));
  frontendProcess.stderr?.on("data", (data) => console.warn(`[Frontend Err] ${data}`));
  frontendProcess.on("exit", (code) => console.log(`[Frontend] Exited with code ${code}`));
}

/** Create Splash Window */
function createSplashWindow() {
  const iconPath = process.platform === "win32"
    ? path.join(ROOT_DIR, "resources", "icon.ico")
    : path.join(ROOT_DIR, "resources", "icon.png");

  splashWindow = new BrowserWindow({
    width: 480,
    height: 360,
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    center: true,
    icon: iconPath,
    webPreferences: { nodeIntegration: false, contextIsolation: true },
  });

  const splashHtml = `
    <!DOCTYPE html>
    <html>
      <head>
        <style>
          body {
            margin: 0;
            padding: 0;
            background: #0B0F17;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            height: 100vh;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            color: #F8FAFC;
            border: 1px solid rgba(212, 175, 55, 0.3);
            border-radius: 24px;
            box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.7);
          }
          .title {
            font-size: 22px;
            font-weight: 700;
            color: #E5C07B;
            letter-spacing: 0.5px;
            margin-top: 20px;
          }
          .subtitle {
            font-size: 13px;
            color: #94A3B8;
            margin-top: 6px;
          }
          .spinner {
            width: 36px;
            height: 36px;
            border: 3px solid rgba(212, 175, 55, 0.2);
            border-top: 3px solid #D4AF37;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin-top: 24px;
          }
          @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        </style>
      </head>
      <body>
        <div style="font-size: 54px;">👓</div>
        <div class="title">AI Spectacle Advisor</div>
        <div class="subtitle">Initializing Optical AI & Virtual Try-On Engine...</div>
        <div class="spinner"></div>
      </body>
    </html>
  `;

  splashWindow.loadURL(`data:text/html;charset=utf-8,${encodeURIComponent(splashHtml)}`);
}

/** Create Main Window */
function createMainWindow() {
  const iconPath = process.platform === "win32"
    ? path.join(ROOT_DIR, "resources", "icon.ico")
    : path.join(ROOT_DIR, "resources", "icon.png");

  mainWindow = new BrowserWindow({
    width: 1440,
    height: 920,
    minWidth: 980,
    minHeight: 640,
    backgroundColor: "#0B0F17",
    icon: iconPath,
    show: false,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      nodeIntegration: false,
      contextIsolation: true,
      webSecurity: false, // Allows cross-origin video/camera streams
    },
  });

  // App native menu
  const template = [
    {
      label: "File",
      submenu: [
        { label: "Home", click: () => mainWindow.loadURL(`http://localhost:${FRONTEND_PORT}`) },
        { label: "AI Face Scanner", click: () => mainWindow.loadURL(`http://localhost:${FRONTEND_PORT}/scan`) },
        { label: "Browse Catalog", click: () => mainWindow.loadURL(`http://localhost:${FRONTEND_PORT}/frames`) },
        { type: "separator" },
        { role: "quit" },
      ],
    },
    {
      label: "View",
      submenu: [
        { role: "reload" },
        { role: "forceReload" },
        { role: "toggleDevTools" },
        { type: "separator" },
        { role: "resetZoom" },
        { role: "zoomIn" },
        { role: "zoomOut" },
        { type: "separator" },
        { role: "togglefullscreen" },
      ],
    },
    {
      label: "Help",
      submenu: [
        {
          label: "API Documentation",
          click: () => shell.openExternal(`http://localhost:${BACKEND_PORT}/api/v1/docs`),
        },
        {
          label: "About AI Spectacle Advisor",
          click: () => {
            const { dialog } = require("electron");
            dialog.showMessageBox(mainWindow, {
              type: "info",
              title: "AI Spectacle Advisor",
              message: "AI Spectacle Advisor v1.0.0",
              detail: "AI-Powered Optical Consultation, Facial Landmark Alignment & Virtual Try-On Platform.",
            });
          },
        },
      ],
    },
  ];

  Menu.setApplicationMenu(Menu.buildFromTemplate(template));

  mainWindow.loadURL(`http://localhost:${FRONTEND_PORT}`);

  mainWindow.once("ready-to-show", () => {
    if (splashWindow && !splashWindow.isDestroyed()) {
      splashWindow.close();
    }
    mainWindow.show();
  });

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

/** Clean up child backend and frontend processes */
function cleanupProcesses() {
  console.log("[Desktop] Cleaning up background processes...");
  if (backendProcess) {
    try {
      if (process.platform === "win32") {
        exec(`taskkill /pid ${backendProcess.pid} /T /F`);
      } else {
        backendProcess.kill("SIGTERM");
      }
    } catch (_) {}
    backendProcess = null;
  }
  if (frontendProcess) {
    try {
      if (process.platform === "win32") {
        exec(`taskkill /pid ${frontendProcess.pid} /T /F`);
      } else {
        frontendProcess.kill("SIGTERM");
      }
    } catch (_) {}
    frontendProcess = null;
  }
}

// App lifecycle
app.whenReady().then(async () => {
  createSplashWindow();

  // Start servers
  await startBackend();
  await startFrontend();

  // Wait for both to be fully responsive
  console.log("[Desktop] Awaiting server readiness...");
  await Promise.all([
    waitForPort(BACKEND_PORT, "/health", 30, 800),
    waitForPort(FRONTEND_PORT, "/", 30, 800),
  ]);

  createMainWindow();

  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createMainWindow();
    }
  });
});

app.on("window-all-closed", () => {
  cleanupProcesses();
  if (process.platform !== "darwin") {
    app.quit();
  }
});

app.on("before-quit", () => {
  cleanupProcesses();
});

ipcMain.on("desktop:open-external", (_, url) => {
  shell.openExternal(url);
});
