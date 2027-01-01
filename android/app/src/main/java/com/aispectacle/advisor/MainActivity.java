package com.aispectacle.advisor;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.ClipData;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.MediaStore;
import android.provider.Settings;
import android.text.InputType;
import android.view.View;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

import androidx.activity.OnBackPressedCallback;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.annotation.NonNull;
import androidx.appcompat.app.AlertDialog;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;
import androidx.core.content.ContextCompat;
import androidx.core.content.FileProvider;
import androidx.core.splashscreen.SplashScreen;
import androidx.swiperefreshlayout.widget.SwipeRefreshLayout;

import com.aispectacle.advisor.ai.OfflineAiManager;

import java.io.File;
import java.io.IOException;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

public class MainActivity extends AppCompatActivity {

    private static final String PREFS_NAME = "ai_spectacle_prefs";
    private static final String KEY_SERVER_URL = "server_url";
    private static final String CHANNEL_ID = "ai_spectacle_updates";
    private static final String EXTRA_TARGET_ROUTE = "target_route";

    private WebView webView;
    private SwipeRefreshLayout swipeRefresh;
    private ProgressBar pageProgress;
    private LinearLayout errorContainer;
    private TextView errorTitle;
    private TextView errorMessage;

    private String currentAppUrl;
    private boolean pageHadError = false;
    private String lastNotificationSignature = "";

    private PermissionRequest pendingWebPermissionRequest;
    private ValueCallback<Uri[]> pendingFileCallback;
    private Uri pendingCameraImageUri;

    private ConnectivityManager connectivityManager;
    private ConnectivityManager.NetworkCallback networkCallback;
    private OfflineAiManager offlineAiManager;

    private final ActivityResultLauncher<String[]> runtimePermissionsLauncher =
            registerForActivityResult(new ActivityResultContracts.RequestMultiplePermissions(), result -> {
                if (pendingWebPermissionRequest != null) {
                    boolean cameraGranted = isPermissionGranted(Manifest.permission.CAMERA);
                    boolean wantsAudio = false;
                    for (String res : pendingWebPermissionRequest.getResources()) {
                        if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(res)) {
                            wantsAudio = true;
                        }
                    }
                    boolean audioGranted = !wantsAudio || isPermissionGranted(Manifest.permission.RECORD_AUDIO);

                    if (cameraGranted) {
                        List<String> grantList = new ArrayList<>();
                        for (String res : pendingWebPermissionRequest.getResources()) {
                            if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(res)) {
                                grantList.add(res);
                            } else if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(res) && audioGranted) {
                                grantList.add(res);
                            }
                        }
                        if (!grantList.isEmpty()) {
                            pendingWebPermissionRequest.grant(grantList.toArray(new String[0]));
                        } else {
                            pendingWebPermissionRequest.deny();
                        }
                    } else {
                        pendingWebPermissionRequest.deny();
                        if (!shouldShowRequestPermissionRationale(Manifest.permission.CAMERA)) {
                            showPermissionSettingsDialog(getString(R.string.perm_camera_title), getString(R.string.perm_camera_denied));
                        } else {
                            Toast.makeText(this, R.string.perm_camera_denied, Toast.LENGTH_LONG).show();
                        }
                    }
                    pendingWebPermissionRequest = null;
                }
            });

    private final ActivityResultLauncher<String> notificationPermissionLauncher =
            registerForActivityResult(new ActivityResultContracts.RequestPermission(), granted -> {
                if (!granted) {
                    Toast.makeText(this, "Notification permission denied. You can enable it later in Settings.", Toast.LENGTH_SHORT).show();
                }
            });

    private final ActivityResultLauncher<Intent> fileChooserLauncher =
            registerForActivityResult(new ActivityResultContracts.StartActivityForResult(), result -> {
                if (pendingFileCallback == null) {
                    return;
                }
                Uri[] results = null;
                if (result.getResultCode() == Activity.RESULT_OK) {
                    Intent data = result.getData();
                    if (data != null) {
                        ClipData clipData = data.getClipData();
                        if (clipData != null && clipData.getItemCount() > 0) {
                            results = new Uri[clipData.getItemCount()];
                            for (int i = 0; i < clipData.getItemCount(); i++) {
                                results[i] = clipData.getItemAt(i).getUri();
                            }
                        } else if (data.getData() != null) {
                            results = new Uri[]{data.getData()};
                        } else if (pendingCameraImageUri != null) {
                            results = new Uri[]{pendingCameraImageUri};
                        }
                    } else if (pendingCameraImageUri != null) {
                        results = new Uri[]{pendingCameraImageUri};
                    }
                }
                pendingFileCallback.onReceiveValue(results);
                pendingFileCallback = null;
                pendingCameraImageUri = null;
            });

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        SplashScreen.installSplashScreen(this);
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        currentAppUrl = loadServerUrl();
        createNotificationChannel();
        offlineAiManager = new OfflineAiManager(this);
        offlineAiManager.initializeAsync();

        webView = findViewById(R.id.webview);
        swipeRefresh = findViewById(R.id.swipe_refresh);
        pageProgress = findViewById(R.id.page_progress);
        errorContainer = findViewById(R.id.error_container);
        errorTitle = findViewById(R.id.error_title);
        errorMessage = findViewById(R.id.error_message);
        Button btnRetry = findViewById(R.id.btn_retry);
        Button btnServerSettings = findViewById(R.id.btn_server_settings);

        btnRetry.setOnClickListener(v -> retryLoad());
        btnServerSettings.setOnClickListener(v -> showServerUrlDialog());

        swipeRefresh.setColorSchemeColors(0xFFD4AF37);
        swipeRefresh.setProgressBackgroundColorSchemeColor(0xFF141B29);
        swipeRefresh.setOnRefreshListener(() -> {
            pageHadError = false;
            webView.reload();
        });
        // Prevent swipe-to-refresh from hijacking upward scroll inside WebView
        webView.setOnScrollChangeListener((v, scrollX, scrollY, oldScrollX, oldScrollY) ->
                swipeRefresh.setEnabled(scrollY == 0));

        configureWebView();
        setupBackNavigation();
        registerNetworkCallback();

        if (savedInstanceState != null) {
            webView.restoreState(savedInstanceState);
        } else {
            String targetRoute = getIntent().getStringExtra(EXTRA_TARGET_ROUTE);
            loadRouteOrHome(targetRoute);
        }
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        String targetRoute = intent.getStringExtra(EXTRA_TARGET_ROUTE);
        if (targetRoute != null && !targetRoute.isEmpty()) {
            loadRouteOrHome(targetRoute);
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    private void configureWebView() {
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setDatabaseEnabled(true);
        settings.setAllowFileAccess(true);
        settings.setAllowContentAccess(true);
        settings.setMediaPlaybackRequiresUserGesture(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE);
        settings.setCacheMode(WebSettings.LOAD_DEFAULT);
        settings.setUseWideViewPort(true);
        settings.setLoadWithOverviewMode(true);
        settings.setSupportZoom(true);
        settings.setBuiltInZoomControls(true);
        settings.setDisplayZoomControls(false);
        settings.setUserAgentString(settings.getUserAgentString() + " AISpectacleApp/" + BuildConfig.VERSION_NAME);

        CookieManager.getInstance().setAcceptCookie(true);
        CookieManager.getInstance().setAcceptThirdPartyCookies(webView, true);

        webView.addJavascriptInterface(new AndroidBridge(), "AndroidBridge");

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String url = uri.toString();
                String configuredHost = Uri.parse(currentAppUrl).getHost();
                String requestHost = uri.getHost();

                if (configuredHost != null && configuredHost.equalsIgnoreCase(requestHost)) {
                    return false;
                }
                if ("localhost".equalsIgnoreCase(requestHost)
                        || "10.0.2.2".equalsIgnoreCase(requestHost)
                        || "127.0.0.1".equalsIgnoreCase(requestHost)) {
                    return false;
                }
                if (url.startsWith("http://") || url.startsWith("https://") || url.startsWith("mailto:") || url.startsWith("tel:")) {
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW, uri));
                    } catch (Exception ignored) {
                    }
                    return true;
                }
                return false;
            }

            @Override
            public void onPageStarted(WebView view, String url, Bitmap favicon) {
                pageHadError = false;
                pageProgress.setVisibility(View.VISIBLE);
                pageProgress.setProgress(15);
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                pageProgress.setVisibility(View.GONE);
                swipeRefresh.setRefreshing(false);
                if (!pageHadError) {
                    errorContainer.setVisibility(View.GONE);
                    webView.setVisibility(View.VISIBLE);
                }
                CookieManager.getInstance().flush();
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) {
                    pageHadError = true;
                    swipeRefresh.setRefreshing(false);
                    pageProgress.setVisibility(View.GONE);
                    showOfflineError(
                            getString(R.string.error_offline_title),
                            getString(R.string.error_offline_message) + "\n\nServer: " + currentAppUrl
                    );
                }
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onProgressChanged(WebView view, int newProgress) {
                if (newProgress < 100) {
                    pageProgress.setVisibility(View.VISIBLE);
                    pageProgress.setProgress(newProgress);
                } else {
                    pageProgress.setVisibility(View.GONE);
                }
            }

            @Override
            public void onPermissionRequest(final PermissionRequest request) {
                runOnUiThread(() -> handleWebPermissionRequest(request));
            }

            @Override
            public boolean onShowFileChooser(
                    WebView webView,
                    ValueCallback<Uri[]> filePathCallback,
                    FileChooserParams fileChooserParams
            ) {
                if (pendingFileCallback != null) {
                    pendingFileCallback.onReceiveValue(null);
                    pendingFileCallback = null;
                }
                pendingFileCallback = filePathCallback;

                Intent contentIntent = new Intent(Intent.ACTION_GET_CONTENT);
                contentIntent.addCategory(Intent.CATEGORY_OPENABLE);
                String[] acceptTypes = fileChooserParams != null ? fileChooserParams.getAcceptTypes() : null;
                if (acceptTypes != null && acceptTypes.length == 1 && !acceptTypes[0].isEmpty()) {
                    contentIntent.setType(acceptTypes[0]);
                } else {
                    contentIntent.setType("image/*");
                }
                if (fileChooserParams != null && fileChooserParams.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) {
                    contentIntent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                }

                List<Intent> extraIntents = new ArrayList<>();
                if (isPermissionGranted(Manifest.permission.CAMERA)) {
                    Intent cameraIntent = createCameraCaptureIntent();
                    if (cameraIntent != null) {
                        extraIntents.add(cameraIntent);
                    }
                }

                Intent chooser = Intent.createChooser(contentIntent, "Select Image");
                if (!extraIntents.isEmpty()) {
                    chooser.putExtra(Intent.EXTRA_INITIAL_INTENTS, extraIntents.toArray(new Intent[0]));
                }

                try {
                    fileChooserLauncher.launch(chooser);
                    return true;
                } catch (Exception ex) {
                    pendingFileCallback = null;
                    Toast.makeText(MainActivity.this, "Unable to open image picker.", Toast.LENGTH_SHORT).show();
                    return false;
                }
            }
        });
    }

    private void handleWebPermissionRequest(PermissionRequest request) {
        Set<String> neededAndroidPerms = new HashSet<>();
        for (String res : request.getResources()) {
            if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(res) && !isPermissionGranted(Manifest.permission.CAMERA)) {
                neededAndroidPerms.add(Manifest.permission.CAMERA);
            } else if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(res) && !isPermissionGranted(Manifest.permission.RECORD_AUDIO)) {
                neededAndroidPerms.add(Manifest.permission.RECORD_AUDIO);
            }
        }

        if (neededAndroidPerms.isEmpty()) {
            request.grant(request.getResources());
            return;
        }

        pendingWebPermissionRequest = request;
        if (neededAndroidPerms.contains(Manifest.permission.CAMERA)
                && shouldShowRequestPermissionRationale(Manifest.permission.CAMERA)) {
            new AlertDialog.Builder(this)
                    .setTitle(R.string.perm_camera_title)
                    .setMessage(R.string.perm_camera_rationale)
                    .setPositiveButton(R.string.action_allow, (d, w) ->
                            runtimePermissionsLauncher.launch(neededAndroidPerms.toArray(new String[0])))
                    .setNegativeButton(R.string.action_cancel, (d, w) -> {
                        if (pendingWebPermissionRequest != null) {
                            pendingWebPermissionRequest.deny();
                            pendingWebPermissionRequest = null;
                        }
                    })
                    .setCancelable(false)
                    .show();
        } else {
            runtimePermissionsLauncher.launch(neededAndroidPerms.toArray(new String[0]));
        }
    }

    private Intent createCameraCaptureIntent() {
        Intent takePictureIntent = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
        if (takePictureIntent.resolveActivity(getPackageManager()) == null) {
            return null;
        }
        try {
            File imageDir = new File(getCacheDir(), "captures");
            if (!imageDir.exists()) {
                //noinspection ResultOfMethodCallIgnored
                imageDir.mkdirs();
            }
            String stamp = new SimpleDateFormat("yyyyMMdd_HHmmss", Locale.US).format(new Date());
            File photoFile = File.createTempFile("spectacle_" + stamp + "_", ".jpg", imageDir);
            pendingCameraImageUri = FileProvider.getUriForFile(
                    this,
                    getPackageName() + ".fileprovider",
                    photoFile
            );
            takePictureIntent.putExtra(MediaStore.EXTRA_OUTPUT, pendingCameraImageUri);
            takePictureIntent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
            return takePictureIntent;
        } catch (IOException ex) {
            pendingCameraImageUri = null;
            return null;
        }
    }

    private void showPermissionSettingsDialog(String title, String message) {
        new AlertDialog.Builder(this)
                .setTitle(title)
                .setMessage(message)
                .setPositiveButton(R.string.action_open_settings, (d, w) -> openAppSettings())
                .setNegativeButton(R.string.action_cancel, null)
                .show();
    }

    private void openAppSettings() {
        Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
        intent.setData(Uri.fromParts("package", getPackageName(), null));
        startActivity(intent);
    }

    private void showServerUrlDialog() {
        final EditText input = new EditText(this);
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        input.setText(currentAppUrl);
        input.setHint("https://your-domain.com or http://192.168.1.x:3000");

        int pad = (int) (20 * getResources().getDisplayMetrics().density);
        LinearLayout box = new LinearLayout(this);
        box.setPadding(pad, pad / 2, pad, 0);
        box.addView(input, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
        ));

        new AlertDialog.Builder(this)
                .setTitle("Server URL")
                .setMessage("Enter the HTTPS production URL or your PC's LAN IP (e.g. http://192.168.1.100:3000):")
                .setView(box)
                .setPositiveButton(R.string.action_save, (dialog, which) -> {
                    String entered = input.getText().toString().trim();
                    if (!entered.startsWith("http://") && !entered.startsWith("https://")) {
                        Toast.makeText(this, "URL must start with http:// or https://", Toast.LENGTH_SHORT).show();
                        return;
                    }
                    if (entered.endsWith("/")) {
                        entered = entered.substring(0, entered.length() - 1);
                    }
                    saveServerUrl(entered);
                    currentAppUrl = entered;
                    retryLoad();
                })
                .setNegativeButton(R.string.action_cancel, null)
                .show();
    }

    private void retryLoad() {
        pageHadError = false;
        errorContainer.setVisibility(View.GONE);
        webView.setVisibility(View.VISIBLE);
        if (!isNetworkAvailable()) {
            showOfflineError(
                    getString(R.string.error_offline_title),
                    "No internet connection detected. Reconnect and tap Retry.\n\nServer: " + currentAppUrl
            );
            return;
        }
        webView.loadUrl(currentAppUrl);
    }

    private void showOfflineError(String title, String message) {
        errorTitle.setText(title);
        errorMessage.setText(message);
        webView.setVisibility(View.GONE);
        errorContainer.setVisibility(View.VISIBLE);
    }

    private void loadRouteOrHome(String route) {
        String base = currentAppUrl.endsWith("/") ? currentAppUrl.substring(0, currentAppUrl.length() - 1) : currentAppUrl;
        String url = (route != null && route.startsWith("/")) ? (base + route) : base;
        if (!isNetworkAvailable()) {
            showOfflineError(
                    getString(R.string.error_offline_title),
                    "No internet connection detected. Reconnect and tap Retry.\n\nServer: " + currentAppUrl
            );
            return;
        }
        webView.loadUrl(url);
    }

    private void setupBackNavigation() {
        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override
            public void handleOnBackPressed() {
                if (webView != null && webView.canGoBack()) {
                    webView.goBack();
                } else {
                    setEnabled(false);
                    getOnBackPressedDispatcher().onBackPressed();
                }
            }
        });
    }

    private void registerNetworkCallback() {
        connectivityManager = (ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE);
        if (connectivityManager == null) return;
        networkCallback = new ConnectivityManager.NetworkCallback() {
            @Override
            public void onAvailable(@NonNull Network network) {
                runOnUiThread(() -> {
                    if (pageHadError && errorContainer.getVisibility() == View.VISIBLE) {
                        retryLoad();
                    }
                });
            }
        };
        try {
            connectivityManager.registerDefaultNetworkCallback(networkCallback);
        } catch (Exception ignored) {
        }
    }

    private boolean isNetworkAvailable() {
        if (connectivityManager == null) return true;
        Network active = connectivityManager.getActiveNetwork();
        if (active == null) return false;
        NetworkCapabilities caps = connectivityManager.getNetworkCapabilities(active);
        return caps != null && (caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)
                || caps.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR)
                || caps.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET));
    }

    private boolean isPermissionGranted(String permission) {
        return ContextCompat.checkSelfPermission(this, permission) == PackageManager.PERMISSION_GRANTED;
    }

    private void createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel channel = new NotificationChannel(
                    CHANNEL_ID,
                    getString(R.string.notification_channel_name),
                    NotificationManager.IMPORTANCE_DEFAULT
            );
            channel.setDescription(getString(R.string.notification_channel_desc));
            NotificationManager manager = getSystemService(NotificationManager.class);
            if (manager != null) {
                manager.createNotificationChannel(channel);
            }
        }
    }

    private void showLocalNotification(String title, String message, String route) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU
                && !isPermissionGranted(Manifest.permission.POST_NOTIFICATIONS)) {
            return;
        }
        String sig = title + "|" + message + "|" + route;
        if (sig.equals(lastNotificationSignature)) {
            return;
        }
        lastNotificationSignature = sig;

        Intent tapIntent = new Intent(this, MainActivity.class);
        tapIntent.addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        if (route != null && !route.isEmpty()) {
            tapIntent.putExtra(EXTRA_TARGET_ROUTE, route);
        }
        int pendingFlags = PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE;
        PendingIntent pendingIntent = PendingIntent.getActivity(this, (int) (System.currentTimeMillis() & 0x7FFF), tapIntent, pendingFlags);

        NotificationCompat.Builder builder = new NotificationCompat.Builder(this, CHANNEL_ID)
                .setSmallIcon(R.mipmap.ic_launcher)
                .setContentTitle(title)
                .setContentText(message)
                .setStyle(new NotificationCompat.BigTextStyle().bigText(message))
                .setPriority(NotificationCompat.PRIORITY_DEFAULT)
                .setAutoCancel(true)
                .setContentIntent(pendingIntent);

        try {
            NotificationManagerCompat.from(this).notify(sig.hashCode(), builder.build());
        } catch (SecurityException ignored) {
        }
    }

    private String loadServerUrl() {
        SharedPreferences prefs = getSharedPreferences(PREFS_NAME, MODE_PRIVATE);
        String saved = prefs.getString(KEY_SERVER_URL, null);
        if (saved != null && (saved.startsWith("http://") || saved.startsWith("https://"))) {
            return saved;
        }
        return BuildConfig.DEFAULT_APP_URL;
    }

    private void saveServerUrl(String url) {
        getSharedPreferences(PREFS_NAME, MODE_PRIVATE).edit().putString(KEY_SERVER_URL, url).apply();
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (webView != null) {
            webView.onPause();
        }
        CookieManager.getInstance().flush();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (webView != null) {
            webView.onResume();
        }
    }

    @Override
    protected void onSaveInstanceState(@NonNull Bundle outState) {
        super.onSaveInstanceState(outState);
        if (webView != null) {
            webView.saveState(outState);
        }
    }

    @Override
    protected void onDestroy() {
        if (connectivityManager != null && networkCallback != null) {
            try {
                connectivityManager.unregisterNetworkCallback(networkCallback);
            } catch (Exception ignored) {
            }
        }
        if (offlineAiManager != null) {
            offlineAiManager.shutdown();
        }
        if (webView != null) {
            webView.destroy();
        }
        super.onDestroy();
    }

    private class AndroidBridge {
        @JavascriptInterface
        public void showNotification(String title, String message, String route) {
            runOnUiThread(() -> showLocalNotification(title, message, route));
        }

        @JavascriptInterface
        public void requestCameraPermission() {
            runOnUiThread(() -> {
                if (!isPermissionGranted(Manifest.permission.CAMERA)) {
                    runtimePermissionsLauncher.launch(new String[]{Manifest.permission.CAMERA});
                }
            });
        }

        @JavascriptInterface
        public void requestNotificationPermission() {
            runOnUiThread(() -> {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU
                        && !isPermissionGranted(Manifest.permission.POST_NOTIFICATIONS)) {
                    if (shouldShowRequestPermissionRationale(Manifest.permission.POST_NOTIFICATIONS)) {
                        new AlertDialog.Builder(MainActivity.this)
                                .setTitle(R.string.perm_notification_title)
                                .setMessage(R.string.perm_notification_rationale)
                                .setPositiveButton(R.string.action_allow, (d, w) ->
                                        notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS))
                                .setNegativeButton(R.string.action_cancel, null)
                                .show();
                    } else {
                        notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS);
                    }
                }
            });
        }

        @JavascriptInterface
        public void openAppSettings() {
            runOnUiThread(MainActivity.this::openAppSettings);
        }

        @JavascriptInterface
        public void openServerSettings() {
            runOnUiThread(MainActivity.this::showServerUrlDialog);
        }

        @JavascriptInterface
        public boolean isNativeAndroid() {
            return true;
        }

        @JavascriptInterface
        public String getAppVersion() {
            return BuildConfig.VERSION_NAME;
        }

        @JavascriptInterface
        public String getOfflineAiStatus() {
            return offlineAiManager != null ? offlineAiManager.getStatusJson() : "{\"initialized\":false}";
        }

        @JavascriptInterface
        public String predictFrameShapeOffline(String featuresJsonArray) {
            return offlineAiManager != null ? offlineAiManager.predictFrameShapeJson(featuresJsonArray) : "{\"success\":false}";
        }

        @JavascriptInterface
        public String classifyFaceShapeOffline(double faceLength, double cheekWidth, double foreheadWidth, double jawWidth) {
            return offlineAiManager != null
                    ? offlineAiManager.classifyFaceShapeJson(faceLength, cheekWidth, foreheadWidth, jawWidth)
                    : "{\"success\":false}";
        }
    }
}
