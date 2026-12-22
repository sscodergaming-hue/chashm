package com.chashm.app;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Bundle;
import android.text.InputType;
import android.view.View;
import android.webkit.CookieManager;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ProgressBar;
import android.widget.Toast;
import android.provider.Settings;
import android.util.Base64;
import java.io.File;
import java.io.FileInputStream;

/**
 * Chashm for Android — a thin, dependency-free WebView shell around a
 * self-hosted Chashm server. The first launch asks for the server URL; the
 * server's PWA-style web app then provides login, the AI lens, payments and
 * the admin panel.
 */
public class MainActivity extends Activity {
    private static final String PREFS = "chashm";
    private static final String KEY_SERVER = "server_url";
    private static final int FILE_CHOOSER_REQUEST = 1001;

    private WebView webView;
    private ProgressBar progress;
    private SharedPreferences prefs;
    private String allowedHost = "";
    private ValueCallback<Uri[]> filePathCallback;
    private AlertDialog errorDialog;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
        setContentView(R.layout.activity_main);

        webView = findViewById(R.id.webview);
        progress = findViewById(R.id.progress);
        configureWebView();

        String saved = prefs.getString(KEY_SERVER, "");
        if (saved == null || saved.isEmpty()) {
            showSetupDialog(false);
        } else {
            loadServer(saved);
        }
        handleCaptureIntent(getIntent());
        maybeStartOverlay();
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        handleCaptureIntent(intent);
    }

    private void maybeStartOverlay() {
        try {
            if (Settings.canDrawOverlays(this)) {
                startService(new Intent(this, OverlayCaptureService.class));
            }
        } catch (Exception ignored) {}
    }

    public void requestOverlayAndCaptureSetup() {
        if (!Settings.canDrawOverlays(this)) {
            Toast.makeText(this, "اجازه نمایش روی برنامه‌ها را فعال کنید", Toast.LENGTH_LONG).show();
            try {
                Intent intent = new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:" + getPackageName()));
                startActivity(intent);
            } catch (Exception e) {
                startActivity(new Intent(Settings.ACTION_SETTINGS));
            }
            return;
        }
        maybeStartOverlay();
        // also guide user to accessibility
        if (ScreenCaptureAccessibilityService.instance == null) {
            Toast.makeText(this, "حالا سرویس Accessibility چشم را فعال کنید", Toast.LENGTH_LONG).show();
            try {
                startActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS));
            } catch (Exception ignored) {}
        } else {
            Toast.makeText(this, "دکمه اسکرین‌شات فعال شد", Toast.LENGTH_SHORT).show();
        }
    }

    private void handleCaptureIntent(Intent intent) {
        if (intent == null || webView == null) return;
        String path = intent.getStringExtra("captured_image_path");
        if (path == null || path.isEmpty()) return;
        intent.removeExtra("captured_image_path");
        try {
            File f = new File(path);
            byte[] bytes = readFileBytes(f);
            try { //noinspection ResultOfMethodCallIgnored
                f.delete();
            } catch (Exception ignored) {}
            if (bytes == null || bytes.length == 0) return;
            // Re-encode as JPEG to reduce size (screenshots can be huge as PNG).
            bytes = maybeCompressCapture(bytes);
            String b64 = Base64.encodeToString(bytes, Base64.NO_WRAP);
            String mime = looksLikeJpeg(bytes) ? "image/jpeg" : "image/png";
            // Pass as JS argument (no localStorage: big screenshots exceed quota).
            String js = "(function(data){"
                    + "window.__chashmPendingCapture=data;"
                    + "if(window.chashmHandleCapture){window.chashmHandleCapture(data);window.__chashmPendingCapture=null;return;}"
                    + "try{localStorage.setItem('chashm_pending_capture',data);}catch(e){}"
                    + "if(location.pathname!=='/app'){location.href='/app#lens';}"
                    + "})('data:" + mime + ";base64," + b64 + "');";
            webView.evaluateJavascript(js, null);
        } catch (Exception ignored) {}
    }

    private static byte[] readFileBytes(File f) {
        try {
            FileInputStream fis = new FileInputStream(f);
            java.io.ByteArrayOutputStream bos = new java.io.ByteArrayOutputStream();
            byte[] buf = new byte[16384];
            int n;
            while ((n = fis.read(buf)) >= 0) {
                if (n > 0) bos.write(buf, 0, n);
            }
            fis.close();
            return bos.toByteArray();
        } catch (Exception e) {
            return null;
        }
    }

    private static boolean looksLikeJpeg(byte[] bytes) {
        return bytes != null && bytes.length > 2 && (bytes[0] & 0xFF) == 0xFF && (bytes[1] & 0xFF) == 0xD8;
    }

    private static byte[] maybeCompressCapture(byte[] bytes) {
        try {
            android.graphics.Bitmap bmp = android.graphics.BitmapFactory.decodeByteArray(bytes, 0, bytes.length);
            if (bmp == null) return bytes;
            // Downscale very large captures to keep memory and transfer reasonable.
            int maxDim = 1600;
            int w = bmp.getWidth();
            int h = bmp.getHeight();
            float scale = Math.min(1f, Math.min((float) maxDim / Math.max(1, w), (float) maxDim / Math.max(1, h)));
            android.graphics.Bitmap outBmp = bmp;
            if (scale < 1f) {
                int nw = Math.max(1, Math.round(w * scale));
                int nh = Math.max(1, Math.round(h * scale));
                outBmp = android.graphics.Bitmap.createScaledBitmap(bmp, nw, nh, true);
                if (outBmp != bmp) bmp.recycle();
            }
            java.io.ByteArrayOutputStream bos = new java.io.ByteArrayOutputStream();
            outBmp.compress(android.graphics.Bitmap.CompressFormat.JPEG, 82, bos);
            outBmp.recycle();
            byte[] jpg = bos.toByteArray();
            // If compression somehow made it bigger, fall back to original.
            return (jpg.length > 0 && jpg.length < bytes.length) ? jpg : bytes;
        } catch (Throwable t) {
            return bytes;
        }
    }

    private void configureWebView() {
        WebSettings s = webView.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);
        s.setDisplayZoomControls(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(true);
        s.setAllowFileAccessFromFileURLs(false);
        s.setAllowUniversalAccessFromFileURLs(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setMediaPlaybackRequiresUserGesture(true);
        s.setUserAgentString(s.getUserAgentString() + " ChashmAndroid/2.0");

        CookieManager cookies = CookieManager.getInstance();
        cookies.setAcceptCookie(true);
        cookies.setAcceptThirdPartyCookies(webView, false);

        webView.setBackgroundColor(0xFF050907);
        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return handleUrl(request.getUrl());
            }

            @Override
            @SuppressWarnings("deprecation")
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                return handleUrl(Uri.parse(url));
            }

            @Override
            public void onPageStarted(WebView view, String url, android.graphics.Bitmap favicon) {
                progress.setVisibility(View.VISIBLE);
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                progress.setVisibility(View.GONE);
                CookieManager.getInstance().flush();
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request != null && request.isForMainFrame()) {
                    showConnectionError();
                }
            }

            @Override
            @SuppressWarnings("deprecation")
            public void onReceivedError(WebView view, int errorCode, String description, String failingUrl) {
                showConnectionError();
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onProgressChanged(WebView view, int newProgress) {
                progress.setProgress(newProgress);
                progress.setVisibility(newProgress >= 100 ? View.GONE : View.VISIBLE);
            }

            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback,
                                             FileChooserParams params) {
                if (filePathCallback != null) {
                    filePathCallback.onReceiveValue(null);
                }
                filePathCallback = callback;

                Intent intent = new Intent(Intent.ACTION_GET_CONTENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                intent.setType("image/*");
                if (params != null && params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) {
                    intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                }
                try {
                    startActivityForResult(
                            Intent.createChooser(intent, getString(R.string.pick_image)),
                            FILE_CHOOSER_REQUEST);
                    return true;
                } catch (ActivityNotFoundException exc) {
                    filePathCallback = null;
                    callback.onReceiveValue(null);
                    Toast.makeText(MainActivity.this, R.string.pick_image_missing, Toast.LENGTH_LONG).show();
                    return false;
                }
            }
        });

        webView.setDownloadListener((url, userAgent, contentDisposition, mimetype, contentLength) -> {
            if (url != null && (url.startsWith("http://") || url.startsWith("https://"))) {
                openExternal(Uri.parse(url));
            }
        });

        webView.addJavascriptInterface(new Object() {
            @android.webkit.JavascriptInterface
            public void enableCaptureButton() {
                runOnUiThread(() -> requestOverlayAndCaptureSetup());
            }
        }, "ChashmAndroid");
    }

    private boolean handleUrl(Uri uri) {
        if (uri == null) {
            return true;
        }
        String scheme = uri.getScheme();
        if (scheme == null) {
            return true;
        }
        scheme = scheme.toLowerCase();
        if ("http".equals(scheme) || "https".equals(scheme)) {
            String host = uri.getHost();
            if (host != null && host.equalsIgnoreCase(allowedHost)) {
                return false;
            }
            openExternal(uri);
            return true;
        }
        if ("about".equals(scheme) || "blob".equals(scheme) || "data".equals(scheme)) {
            return false;
        }
        openExternal(uri);
        return true;
    }

    private void openExternal(Uri uri) {
        try {
            Intent intent = new Intent(Intent.ACTION_VIEW, uri);
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivity(intent);
        } catch (ActivityNotFoundException exc) {
            Toast.makeText(this, R.string.no_app_for_link, Toast.LENGTH_SHORT).show();
        }
    }

    private String normalizeServer(String raw) {
        if (raw == null) {
            return null;
        }
        String value = raw.trim();
        if (value.isEmpty()) {
            return null;
        }
        if (!value.matches("(?i)^https?://.*")) {
            value = "https://" + value;
        }
        while (value.endsWith("/")) {
            value = value.substring(0, value.length() - 1);
        }
        try {
            Uri uri = Uri.parse(value);
            String scheme = uri.getScheme();
            String host = uri.getHost();
            if (scheme == null || host == null || host.isEmpty()) {
                return null;
            }
            scheme = scheme.toLowerCase();
            if (!"http".equals(scheme) && !"https".equals(scheme)) {
                return null;
            }
            return value;
        } catch (Exception exc) {
            return null;
        }
    }

    private void loadServer(String url) {
        String normalized = normalizeServer(url);
        if (normalized == null) {
            showSetupDialog(false);
            return;
        }
        Uri uri = Uri.parse(normalized);
        allowedHost = uri.getHost() == null ? "" : uri.getHost();
        if (errorDialog != null && errorDialog.isShowing()) {
            errorDialog.dismiss();
        }
        progress.setProgress(0);
        progress.setVisibility(View.VISIBLE);
        webView.loadUrl(normalized + "/app");
    }

    private void showSetupDialog(boolean allowCancel) {
        if (isFinishing()) {
            return;
        }
        final EditText input = new EditText(this);
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        input.setHint(R.string.setup_hint);
        input.setSingleLine(true);
        String saved = prefs.getString(KEY_SERVER, "");
        input.setText(saved == null ? "" : saved);
        input.setSelection(input.getText().length());

        int pad = Math.round(20 * getResources().getDisplayMetrics().density);
        FrameLayout box = new FrameLayout(this);
        box.setPadding(pad, pad / 2, pad, 0);
        box.addView(input);

        AlertDialog.Builder builder = new AlertDialog.Builder(this)
                .setTitle(R.string.setup_title)
                .setMessage(R.string.setup_message)
                .setView(box)
                .setCancelable(false)
                .setPositiveButton(R.string.setup_save, null);
        if (allowCancel) {
            builder.setNegativeButton(R.string.action_cancel, (dialog, which) -> { });
        } else {
            builder.setNegativeButton(R.string.action_exit, (dialog, which) -> finish());
        }
        final AlertDialog dialog = builder.create();
        dialog.setOnShowListener(d -> dialog.getButton(AlertDialog.BUTTON_POSITIVE)
                .setOnClickListener(v -> {
                    String normalized = normalizeServer(input.getText().toString());
                    if (normalized == null) {
                        Toast.makeText(this, R.string.setup_invalid, Toast.LENGTH_LONG).show();
                        return;
                    }
                    prefs.edit().putString(KEY_SERVER, normalized).apply();
                    dialog.dismiss();
                    loadServer(normalized);
                }));
        dialog.show();
        input.requestFocus();
    }

    private void showConnectionError() {
        if (isFinishing() || (errorDialog != null && errorDialog.isShowing())) {
            return;
        }
        progress.setVisibility(View.GONE);
        final String saved = prefs.getString(KEY_SERVER, "");
        errorDialog = new AlertDialog.Builder(this)
                .setTitle(R.string.connection_title)
                .setMessage(R.string.connection_message)
                .setPositiveButton(R.string.action_retry, (dialog, which) -> loadServer(saved))
                .setNeutralButton(R.string.action_change_server, (dialog, which) -> showSetupDialog(true))
                .setNegativeButton(R.string.action_cancel, null)
                .show();
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
            return;
        }
        new AlertDialog.Builder(this)
                .setTitle(R.string.exit_title)
                .setMessage(R.string.exit_message)
                .setPositiveButton(R.string.action_exit, (dialog, which) -> finish())
                .setNeutralButton(R.string.action_change_server, (dialog, which) -> showSetupDialog(true))
                .setNegativeButton(R.string.action_cancel, null)
                .show();
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == FILE_CHOOSER_REQUEST) {
            if (filePathCallback == null) {
                super.onActivityResult(requestCode, resultCode, data);
                return;
            }
            Uri[] results = WebChromeClient.FileChooserParams.parseResult(resultCode, data);
            filePathCallback.onReceiveValue(results);
            filePathCallback = null;
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    @Override
    protected void onPause() {
        if (webView != null) {
            webView.onPause();
        }
        CookieManager.getInstance().flush();
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        maybeStartOverlay();
        if (webView != null) {
            webView.onResume();
        }
    }

    @Override
    protected void onDestroy() {
        if (errorDialog != null && errorDialog.isShowing()) {
            errorDialog.dismiss();
        }
        if (filePathCallback != null) {
            filePathCallback.onReceiveValue(null);
            filePathCallback = null;
        }
        if (webView != null) {
            webView.stopLoading();
            webView.setWebChromeClient(null);
            webView.setWebViewClient(new WebViewClient());
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }
}
