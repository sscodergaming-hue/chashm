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
                    File out = new File(getCacheDir(), "last_capture.png");
                    FileOutputStream fos = new FileOutputStream(out);
                    copy.compress(Bitmap.CompressFormat.PNG, 100, fos);
                    fos.flush(); fos.close();
                    copy.recycle(); bmp.recycle();
                    screenshotResult.getHardwareBuffer().close();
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
