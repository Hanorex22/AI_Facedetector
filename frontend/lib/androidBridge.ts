/**
 * Optional native bridge helper for the AI Spectacle Advisor Android WebView app.
 * Safe no-op on desktop browsers and iOS/web deployments.
 */

export interface AndroidBridgeInterface {
  showNotification(title: string, message: string, route?: string): void;
  requestCameraPermission(): void;
  requestNotificationPermission(): void;
  openAppSettings(): void;
  openServerSettings(): void;
  isNativeAndroid(): boolean;
  getAppVersion(): string;
}

declare global {
  interface Window {
    AndroidBridge?: AndroidBridgeInterface;
  }
}

export function isAndroidApp(): boolean {
  if (typeof window === "undefined") return false;
  return Boolean(window.AndroidBridge?.isNativeAndroid?.());
}

export function sendAppNotification(title: string, message: string, route = "/"): void {
  if (typeof window === "undefined") return;
  if (window.AndroidBridge?.showNotification) {
    window.AndroidBridge.showNotification(title, message, route);
    return;
  }
  if ("Notification" in window && Notification.permission === "granted") {
    new Notification(title, { body: message, icon: "/icon-192.png" });
  }
}

export function requestAndroidNotificationPermission(): void {
  if (typeof window !== "undefined" && window.AndroidBridge?.requestNotificationPermission) {
    window.AndroidBridge.requestNotificationPermission();
  }
}

export function openAndroidServerSettings(): void {
  if (typeof window !== "undefined" && window.AndroidBridge?.openServerSettings) {
    window.AndroidBridge.openServerSettings();
  }
}
