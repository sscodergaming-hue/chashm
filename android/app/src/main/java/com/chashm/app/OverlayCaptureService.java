package com.chashm.app;

import android.app.Service;
import android.content.Intent;
import android.graphics.PixelFormat;
import android.os.Build;
import android.os.IBinder;
import android.provider.Settings;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.TextView;
import android.widget.Toast;

public class OverlayCaptureService extends Service {
    private WindowManager wm;
    private View bubble;

    @Override public IBinder onBind(Intent intent) { return null; }

    @Override public void onCreate() {
        super.onCreate();
        if (!Settings.canDrawOverlays(this)) { stopSelf(); return; }
        wm = (WindowManager) getSystemService(WINDOW_SERVICE);
        TextView tv = new TextView(this);
        tv.setText("◉");
        tv.setTextSize(22);
        tv.setTextColor(0xFF2DE38A);
        tv.setBackgroundColor(0xCC08121C);
        tv.setPadding(28, 18, 28, 18);
        tv.setClickable(true);
        bubble = tv;

        int type = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY : WindowManager.LayoutParams.TYPE_PHONE;
        final WindowManager.LayoutParams lp = new WindowManager.LayoutParams(
                WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.WRAP_CONTENT,
                type,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
                PixelFormat.TRANSLUCENT);
        lp.gravity = Gravity.TOP | Gravity.START;
        lp.x = 20; lp.y = 300;

        tv.setOnClickListener(v -> {
            ScreenCaptureAccessibilityService svc = ScreenCaptureAccessibilityService.instance;
            if (svc == null) {
                Toast.makeText(this, "Accessibility را برای چشم فعال کنید", Toast.LENGTH_LONG).show();
                Intent i = new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS);
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(i);
                return;
            }
            // small delay so button press UI settles
            tv.postDelayed(svc::captureOnce, 350);
        });

        tv.setOnTouchListener(new View.OnTouchListener() {
            float dx, dy; int sx, sy; boolean moved;
            @Override public boolean onTouch(View v, MotionEvent e) {
                switch (e.getAction()) {
                    case MotionEvent.ACTION_DOWN: dx=e.getRawX(); dy=e.getRawY(); sx=lp.x; sy=lp.y; moved=false; return false;
                    case MotionEvent.ACTION_MOVE:
                        float mx=e.getRawX()-dx, my=e.getRawY()-dy;
                        if (Math.abs(mx)>10 || Math.abs(my)>10) { moved=true; lp.x=sx+(int)mx; lp.y=sy+(int)my; wm.updateViewLayout(bubble, lp); }
                        return moved;
                    default: return false;
                }
            }
        });
        wm.addView(bubble, lp);
    }

    @Override public void onDestroy() {
        super.onDestroy();
        if (bubble != null && wm != null) { try { wm.removeView(bubble); } catch (Exception ignored) {} }
    }
}
