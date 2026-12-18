package com.optic.notchcal;
import android.hardware.camera2.CameraDevice;
import android.util.Log;
public class CamState extends CameraDevice.StateCallback {
    final NotchActivity a;
    CamState(NotchActivity a) { this.a = a; }
    @Override public void onOpened(CameraDevice d) { a.onOpened(d); }
    @Override public void onDisconnected(CameraDevice d) { d.close(); a.cam = null; }
    @Override public void onError(CameraDevice d, int e) { Log.e(NotchActivity.TAG, "camera error " + e); d.close(); a.cam = null; }
}
