# AI Spectacle Advisor — Cross-Platform Production Application

**AI Spectacle Advisor** is an end-to-end, cross-platform optical consultation platform providing real-time facial landmark detection, face shape analysis, color harmony matching, and photorealistic virtual try-on.

The project is packaged as a real installable native application across:
* **Android Phones & Tablets** (Installable APK and Google Play Store AAB)
* **iPhone & iPad** (Native iOS Xcode project with camera permissions)
* **Windows Laptops & Desktops** (NSIS Installer `.exe` and Portable `.exe`)
* **macOS Laptops & Desktops** (DMG installer and `.app` bundle)
* **Linux Systems** (AppImage and Debian package `.deb`)
* **Progressive Web App (PWA)** (Installable via Chrome / Safari on any mobile or desktop device)

---

## Key Capabilities

* **Real-Time AI Facial Mesh & Try-On**: 468+ point facial mesh tracking with iris pupil alignment, yaw/pitch perspective warp, and drop shadow rendering.
* **Works on Any Device**: Touch pinch-to-zoom and drag positioning on mobile screens, front/rear camera flip toggle, and high-DPI Retina canvas rendering.
* **Offline & Online Resilience**: Built-in service worker caching static assets and catalog frames. Offline snapshots saved to local storage when disconnected.
* **Production Architecture**: FastAPI + SQLAlchemy + SQLite/PostgreSQL backend with Next.js 14 + TailwindCSS frontend, bridged by Electron (Desktop) and Capacitor (Mobile).

---

## Quick Start (Web & Local API)

### 1. Prerequisites
* **Python 3.10+** (Python 3.10 to 3.13 supported)
* **Node.js 18+** (Node.js 20 or 24 recommended)
* **npm** or **yarn**

### 2. Install Python Dependencies
From the repository root:
```bash
pip install -r requirements.txt
```

### 3. Install Frontend Dependencies
```bash
cd frontend
npm install
cd ..
```

### 4. Start Development Servers
You can start both servers simultaneously:
* **Windows**: Double-click `run_desktop.bat` or run:
  ```bash
  npm run dev
  ```
* **macOS / Linux**:
  ```bash
  bash tests/start.sh
  ```

* **Frontend Web App**: `http://localhost:3000`
* **Backend REST API**: `http://localhost:8000`
* **Interactive API Docs (Swagger)**: `http://localhost:8000/api/v1/docs`

---

## Windows Desktop Application (EXE)

### One-Click Desktop Launch
Run the desktop app directly:
```cmd
run_desktop.bat
```
This automatically initializes the backend, serves the frontend, and launches the native Electron window with dark luxury styling and native menus.

### Building Windows Installer (`.exe`)
To generate an installable Windows Setup `.exe`:
```cmd
build_windows_installer.bat
```
* Or via npm:
  ```bash
  npm run build:windows
  ```
The installer will be generated in `dist/`:
* `dist/AI-Spectacle-Advisor-Setup-1.0.0.exe` (Full NSIS Installer with desktop shortcut)
* `dist/AI-Spectacle-Advisor-1.0.0.exe` (Portable standalone executable)

---

## Android Mobile Application (APK & AAB)

The Android project is pre-configured in `android/` with complete camera permissions, network security configs, splash screens, and adaptive launcher icons.

### One-Click Debug APK Build
```cmd
build_apk.bat
```
* Output APK location:
  `android/app/build/outputs/apk/debug/app-debug.apk`

### Install onto Connected Phone
```bash
adb install -r android/app/build/outputs/apk/debug/app-debug.apk
```

### Build Release APK / App Bundle (AAB) via Android Studio
1. Open **Android Studio**.
2. Select **Open** and choose the `android/` directory inside this project.
3. Wait for Gradle sync to finish.
4. Click **Build** -> **Generate Signed Bundle / APK**.
5. Select **Android App Bundle (AAB)** for Google Play or **APK** for direct sideloading.
6. Choose your keystore and click **Finish**.

> [!TIP]
> **Connecting to Local Backend from a Physical Mobile Phone**:
> When testing on a physical phone connected over Wi-Fi, ensure your phone and computer are on the same Wi-Fi network. Update `NEXT_PUBLIC_API_URL` or `capacitor.config.ts` server URL with your computer's local IP (e.g., `http://192.168.1.100:8000/api/v1`).

---

## iOS Mobile Application (iPhone / iPad)

The iOS project is configured in `ios/App/` with Xcode configuration, CocoaPods Podfile, and camera privacy descriptions (`NSCameraUsageDescription`).

### Build Steps for macOS:
1. Ensure CocoaPods is installed:
   ```bash
   sudo gem install cocoapods
   ```
2. Build frontend and sync iOS Capacitor project:
   ```bash
   npm run build:frontend
   npx cap sync ios
   ```
3. Open project in Xcode:
   ```bash
   npx cap open ios
   ```
4. In Xcode:
   * Select your target device (Physical iPhone or Simulator).
   * Go to **Signing & Capabilities** and select your Apple Developer Team.
   * Click the **Run** button (or press `Cmd + R`).

---

## macOS & Linux Desktop Builds

### macOS (DMG Installer & .app)
Run on a macOS machine:
```bash
npm run build:mac
```
Generates `dist/AI-Spectacle-Advisor-Mac-1.0.0.dmg`.

### Linux (AppImage & .deb)
Run on a Linux machine:
```bash
npm run build:linux
```
Generates `dist/AI-Spectacle-Advisor-Linux-1.0.0.AppImage` and `.deb`.

---

## AI Virtual Try-On & Mobile Gestures

* **Real-time Live Camera**: Runs client-side MediaPipe FaceMesh at 30 FPS.
* **Camera Flip**: Tap the camera flip button (`RefreshCw` icon) to toggle between Front and Rear cameras on phones.
* **Touch Pinch-to-Zoom**: Pinch two fingers on the try-on canvas to scale the spectacle frame.
* **Touch Drag-to-Align**: Drag one finger on the canvas to fine-tune horizontal and vertical placement.
* **Double-Tap Reset**: Double tap the canvas to reset adjustments to optical defaults.
* **Snapshot Storage**: Snapshots are saved both to the backend and cached locally in `localStorage` for offline review.

---

## Project Structure

```
├── requirements.txt               # Root Python dependencies
├── package.json                   # Root unified build & execution scripts
├── capacitor.config.ts            # Mobile Capacitor configuration
├── electron-builder.yml           # Desktop packaging specification
├── run_desktop.bat                # One-click Windows desktop runner
├── build_windows_installer.bat    # One-click Windows EXE builder
├── build_apk.bat                  # One-click Android APK builder
├── scripts/
│   └── generate_app_assets.py     # Brand emblem, icons, and splash generator
├── resources/                     # Desktop icons and splash graphics
├── electron/
│   ├── main.js                    # Electron desktop main process
│   └── preload.js                 # Context isolation bridge
├── android/                       # Native Android Studio Gradle project
│   ├── app/src/main/
│   │   ├── AndroidManifest.xml   # Camera and network security permissions
│   │   ├── res/                   # Adaptive icons and splash drawables
│   │   └── java/com/aispectacle/  # Native MainActivity
├── ios/                           # Native Xcode CocoaPods project
│   └── App/                       # Podfile, Info.plist, and AppDelegate
├── frontend/                      # Next.js 14 Web Application
│   ├── public/                    # PWA manifest, service worker, brand icons
│   ├── app/                       # Routes: /, /scan, /try-on/[frameId], /frames, /admin
│   └── lib/                       # API clients, MediaPipe face mesh, SVG generators
├── backend/                       # FastAPI REST API Backend
│   ├── main.py                    # Server entrypoint and static mounts
│   └── app/api/v1/                # Routes: analysis, frames, try-on, auth, admin
├── ai/                            # AI pipeline: face detection, proportion, try-on
├── database/                      # SQLite schema and seed catalog
└── storage/                       # 32 frame PNG assets, uploads, and try-on snapshots
```

---

## Verification & Testing

Verify that all automated test suites pass:
```bash
# Run Backend AI Pipeline & API Tests
python -m pytest backend/tests

# Run Frontend Production Build & Type Verification
cd frontend && npm run build
```

---

## License
MIT License. Built for precision optical consultation and virtual try-on.
