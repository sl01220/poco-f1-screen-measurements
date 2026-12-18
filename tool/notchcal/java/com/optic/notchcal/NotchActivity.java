package com.optic.notchcal;

import android.app.Activity;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageManager;
import android.graphics.ImageFormat;
import android.hardware.camera2.*;
import android.media.Image;
import android.media.ImageReader;
import android.os.Bundle;
import android.os.Handler;
import android.os.HandlerThread;
import android.util.Log;
import android.util.Size;
import android.view.Surface;
import android.view.View;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import java.io.File;
import java.io.FileOutputStream;
import java.nio.ByteBuffer;
import java.util.Arrays;

/* Notch calibration tool: draws test patterns into the display cutout area and shoots the
   front camera (the phone looks at itself in a mirror). Driven over adb:
   am broadcast -a com.optic.notchcal.CMD [--es mode grid|solid|rows|cols|outline] [--ei step N]
     [--es color #rrggbb] [--es path "x,y x,y ..."] [--ei shoot 1] [--ei iso N --el exp NS] [--es name tag] */
public class NotchActivity extends Activity {
    static final String TAG = "notchcal";
    PatternView pv;
    CmdReceiver rx;
    HandlerThread camThread;
    Handler camH;
    CameraDevice cam;
    CameraCaptureSession sess;
    ImageReader jpeg, yuv;
    int iso = 0; long expNs = 0;
    String pendingName = null;
    int shotCount = 0;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        Window w = getWindow();
        WindowManager.LayoutParams lp = w.getAttributes();
        lp.layoutInDisplayCutoutMode = 3; // ALWAYS: draw into the cutout area
        lp.screenBrightness = 1f;
        w.setAttributes(lp);
        w.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON | WindowManager.LayoutParams.FLAG_FULLSCREEN
                | WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS);
        pv = new PatternView(this);
        setContentView(pv);
        rx = new CmdReceiver(this);
        IntentFilter f = new IntentFilter("com.optic.notchcal.CMD");
        if (android.os.Build.VERSION.SDK_INT >= 33) registerReceiver(rx, f, 2 /* RECEIVER_EXPORTED */);
        else registerReceiver(rx, f);
        camThread = new HandlerThread("cam"); camThread.start(); camH = new Handler(camThread.getLooper());
        if (checkSelfPermission("android.permission.CAMERA") != PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{"android.permission.CAMERA"}, 1);
        handle(getIntent());
    }

    @Override public void onWindowFocusChanged(boolean has) {
        super.onWindowFocusChanged(has);
        if (has && android.os.Build.VERSION.SDK_INT >= 30) {
            WindowInsetsController c = getWindow().getInsetsController();
            if (c != null) {
                c.hide(WindowInsets.Type.systemBars());
                c.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
            }
        }
    }

    @Override protected void onNewIntent(Intent i) { super.onNewIntent(i); handle(i); }
    @Override public void onRequestPermissionsResult(int rc, String[] p, int[] g) { openCam(); }
    @Override protected void onResume() { super.onResume(); openCam(); }
    @Override protected void onPause() { super.onPause(); closeCam(); }
    @Override protected void onDestroy() { super.onDestroy(); try { unregisterReceiver(rx); } catch (Exception e) {} camThread.quitSafely(); }

    void handle(Intent i) {
        if (i == null) return;
        String mode = i.getStringExtra("mode");
        if (mode != null) pv.mode = mode;
        if (i.hasExtra("step")) pv.step = Math.max(1, i.getIntExtra("step", 10));
        if (i.hasExtra("color")) pv.color = android.graphics.Color.parseColor(i.getStringExtra("color"));
        if (i.hasExtra("path")) pv.setPath(i.getStringExtra("path"));
        if (i.hasExtra("iso")) iso = i.getIntExtra("iso", 0);
        if (i.hasExtra("exp")) expNs = i.getLongExtra("exp", 0);
        pv.invalidate();
        if (i.getIntExtra("shoot", 0) == 1) {
            String n = i.getStringExtra("name");
            pendingName = n != null ? n : ("shot" + (++shotCount));
            // let the pattern reach the screen and exposure settle before capturing
            camH.postDelayed(this::shoot, 700);
        }
        Log.i(TAG, "mode=" + pv.mode + " step=" + pv.step + " iso=" + iso + " exp=" + expNs);
    }

    String frontId(CameraManager m) throws CameraAccessException {
        for (String id : m.getCameraIdList()) {
            Integer f = m.getCameraCharacteristics(id).get(CameraCharacteristics.LENS_FACING);
            if (f != null && f == CameraCharacteristics.LENS_FACING_FRONT) return id;
        }
        return null;
    }

    void openCam() {
        if (cam != null || checkSelfPermission("android.permission.CAMERA") != PackageManager.PERMISSION_GRANTED) return;
        try {
            CameraManager m = getSystemService(CameraManager.class);
            String id = frontId(m);
            if (id == null) { Log.e(TAG, "no front camera"); return; }
            CameraCharacteristics cc = m.getCameraCharacteristics(id);
            android.hardware.camera2.params.StreamConfigurationMap map = cc.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
            Size[] js = map.getOutputSizes(ImageFormat.JPEG);
            Size big = js[0];
            for (Size s : js) if ((long) s.getWidth() * s.getHeight() > (long) big.getWidth() * big.getHeight()) big = s;
            Log.i(TAG, "front " + id + " jpeg " + big + " sizes " + Arrays.toString(js));
            jpeg = ImageReader.newInstance(big.getWidth(), big.getHeight(), ImageFormat.JPEG, 2);
            jpeg.setOnImageAvailableListener(this::saveJpeg, camH);
            yuv = ImageReader.newInstance(640, 480, ImageFormat.YUV_420_888, 3);
            yuv.setOnImageAvailableListener(r -> { Image im = r.acquireLatestImage(); if (im != null) im.close(); }, camH);
            m.openCamera(id, new CamState(this), camH);
        } catch (Exception e) { Log.e(TAG, "open", e); }
    }

    void closeCam() {
        try { if (sess != null) sess.close(); } catch (Exception e) {}
        try { if (cam != null) cam.close(); } catch (Exception e) {}
        sess = null; cam = null;
        if (jpeg != null) { jpeg.close(); jpeg = null; }
        if (yuv != null) { yuv.close(); yuv = null; }
    }

    void onOpened(CameraDevice d) {
        cam = d;
        try {
            d.createCaptureSession(Arrays.asList(yuv.getSurface(), jpeg.getSurface()), new SessState(this), camH);
        } catch (Exception e) { Log.e(TAG, "session", e); }
    }

    void applyExposure(CaptureRequest.Builder b) {
        b.set(CaptureRequest.CONTROL_AF_MODE, CaptureRequest.CONTROL_AF_MODE_OFF);
        if (iso > 0 && expNs > 0) {
            b.set(CaptureRequest.CONTROL_AE_MODE, CaptureRequest.CONTROL_AE_MODE_OFF);
            b.set(CaptureRequest.SENSOR_SENSITIVITY, iso);
            b.set(CaptureRequest.SENSOR_EXPOSURE_TIME, expNs);
        } else b.set(CaptureRequest.CONTROL_AE_MODE, CaptureRequest.CONTROL_AE_MODE_ON);
        b.set(CaptureRequest.NOISE_REDUCTION_MODE, CaptureRequest.NOISE_REDUCTION_MODE_HIGH_QUALITY);
        b.set(CaptureRequest.EDGE_MODE, CaptureRequest.EDGE_MODE_OFF);
    }

    void onConfigured(CameraCaptureSession s) {
        sess = s;
        try {
            CaptureRequest.Builder b = cam.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW);
            b.addTarget(yuv.getSurface());
            applyExposure(b);
            s.setRepeatingRequest(b.build(), null, camH);
            Log.i(TAG, "camera ready");
        } catch (Exception e) { Log.e(TAG, "repeat", e); }
    }

    void shoot() {
        if (sess == null) { Log.e(TAG, "shoot: camera not ready"); return; }
        try {
            CaptureRequest.Builder b = cam.createCaptureRequest(CameraDevice.TEMPLATE_STILL_CAPTURE);
            b.addTarget(jpeg.getSurface());
            applyExposure(b);
            b.set(CaptureRequest.JPEG_QUALITY, (byte) 100);
            sess.capture(b.build(), null, camH);
        } catch (Exception e) { Log.e(TAG, "shoot", e); }
    }

    void saveJpeg(ImageReader r) {
        Image im = r.acquireNextImage();
        if (im == null) return;
        try {
            ByteBuffer buf = im.getPlanes()[0].getBuffer();
            byte[] data = new byte[buf.remaining()]; buf.get(data);
            File dir = getExternalFilesDir(null);
            File f = new File(dir, (pendingName != null ? pendingName : "shot") + ".jpg");
            FileOutputStream o = new FileOutputStream(f); o.write(data); o.close();
            Log.i(TAG, "SAVED " + f.getAbsolutePath() + " " + data.length);
        } catch (Exception e) { Log.e(TAG, "save", e); }
        finally { im.close(); }
    }
}
