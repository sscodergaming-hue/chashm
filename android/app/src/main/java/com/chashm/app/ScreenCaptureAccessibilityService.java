package com.chashm.app;

import android.accessibilityservice.AccessibilityService;
import android.accessibilityservice.AccessibilityServiceInfo;
import android.content.Intent;
import android.graphics.Bitmap;
import android.os.Build;
import android.view.Display;
import android.view.accessibility.AccessibilityEvent;

import java.io.File;
import java.io.FileOutputStream;
import java.util.concurrent.Executor;

public class ScreenCaptureAccessibilityService extends AccessibilityService {
    public static ScreenCaptureAccessibilityService instance;

    @Override
    protected void onServiceConnected() {
        super.onServiceConnected();
        instance = this;
    }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent event) { }

    @Override
    public void onInterrupt() { }

    @Override
    public void onDestroy() {
        super.onDestroy();
        if (instance == this) instance = null;
    }

    public void captureOnce() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R) return;
        Executor executor = getMainExecutor();
        takeScreenshot(Display.DEFAULT_DISPLAY, executor, new TakeScreenshotCallback() {
            @Override
            public void onSuccess(ScreenshotResult screenshotResult) {
                try {
                    Bitmap bmp = Bitmap.wrapHardwareBuffer(screenshotResult.getHardwareBuffer(), screenshotResult.getColorSpace());
                    if (bmp == null) return;
                    Bitmap copy = bmp.copy(Bitmap.Config.ARGB_8888, false);
                    bmp.recycle();
                    screenshotResult.getHardwareBuffer().close();
                    // Downscale very large screenshots to keep memory/transfer reasonable.
                    int maxDim = 1600;
                    int w = copy.getWidth();
                    int h = copy.getHeight();
                    Bitmap scaled = copy;
                    float scale = Math.min(1f, Math.min((float) maxDim / Math.max(1, w), (float) maxDim / Math.max(1, h)));
                    if (scale < 1f) {
                        int nw = Math.max(1, Math.round(w * scale));
                        int nh = Math.max(1, Math.round(h * scale));
                        scaled = Bitmap.createScaledBitmap(copy, nw, nh, true);
                        if (scaled != copy) copy.recycle();
                    }
                    File out = new File(getCacheDir(), "last_capture.jpg");
                    FileOutputStream fos = new FileOutputStream(out);
                    scaled.compress(Bitmap.CompressFormat.JPEG, 82, fos);
                    fos.flush();
                    fos.close();
                    scaled.recycle();
                    Intent i = new Intent(ScreenCaptureAccessibilityService.this, MainActivity.class);
                    i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
                    i.putExtra("captured_image_path", out.getAbsolutePath());
                    startActivity(i);
                } catch (Exception ignored) { }
            }

            @Override
            public void onFailure(int errorCode) { }
        });
    }
}
