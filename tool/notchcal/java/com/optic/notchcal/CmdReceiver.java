package com.optic.notchcal;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
public class CmdReceiver extends BroadcastReceiver {
    final NotchActivity a;
    CmdReceiver(NotchActivity a) { this.a = a; }
    @Override public void onReceive(Context c, Intent i) { a.handle(i); }
}
