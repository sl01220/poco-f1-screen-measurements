package com.optic.notchcal;
import android.hardware.camera2.CameraCaptureSession;
import android.util.Log;
public class SessState extends CameraCaptureSession.StateCallback {
    final NotchActivity a;
    SessState(NotchActivity a) { this.a = a; }
    @Override public void onConfigured(CameraCaptureSession s) { a.onConfigured(s); }
    @Override public void onConfigureFailed(CameraCaptureSession s) { Log.e(NotchActivity.TAG, "session config failed"); }
}
