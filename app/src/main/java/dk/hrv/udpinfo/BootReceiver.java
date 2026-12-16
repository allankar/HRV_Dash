package dk.hrv.udpinfo;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.NetworkInfo;
import android.net.wifi.WifiInfo;
import android.net.wifi.WifiManager;
import android.os.SystemClock;

/**
 * Starter HR-V Info automatisk ved opstart af bilen på Honda Connect (Android 4.0.4):
 *  1) Ved koldstart (BOOT_COMPLETED / QUICKBOOT_POWERON) med 5 sek. forsinkelse via AlarmManager,
 *     så appen åbner efter Hondas egen startskærm.
 *  2) Ved varm standby-opvågning så snart Honda Connect forbinder til ESP32'ens Wi-Fi ("HRV_DASH").
 */
public class BootReceiver extends BroadcastReceiver {

    private static final String TARGET_SSID = "HRV_DASH";
    private static final String PREFS_NAME = "hrv_trip_prefs";
    private static final String KEY_AUTO_START = "auto_start";
    private static final String KEY_DATA_SOURCE = "data_source";
    private static final String DATA_SOURCE_ESP32 = "esp32";
    private static final long WIFI_DEBOUNCE_MS = 15000L;
    private static volatile long lastWifiLaunchMs = 0L;

    @Override
    public void onReceive(Context context, Intent intent) {
        if (context == null || intent == null) return;
        String action = intent.getAction();
        if (action == null) return;

        SharedPreferences prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
        if (!prefs.getBoolean(KEY_AUTO_START, true)) return;

        if (Intent.ACTION_BOOT_COMPLETED.equals(action)
                || "android.intent.action.QUICKBOOT_POWERON".equals(action)) {
            scheduleLaunch(context, 5000L);
            return;
        }

        if (WifiManager.NETWORK_STATE_CHANGED_ACTION.equals(action)) {
            if (MainActivity.isForeground) return;
            String src = prefs.getString(KEY_DATA_SOURCE, DATA_SOURCE_ESP32);
            if (!DATA_SOURCE_ESP32.equals(src)) return;
            NetworkInfo ni = intent.getParcelableExtra(WifiManager.EXTRA_NETWORK_INFO);
            if (ni == null || !ni.isConnected()) return;

            String ssid = getConnectedSsid(context);
            if (!TARGET_SSID.equalsIgnoreCase(ssid)) return;

            long now = SystemClock.elapsedRealtime();
            if (now - lastWifiLaunchMs < WIFI_DEBOUNCE_MS) return;
            lastWifiLaunchMs = now;

            launchNow(context);
        }
    }

    private static String getConnectedSsid(Context context) {
        try {
            WifiManager wm = (WifiManager) context.getApplicationContext().getSystemService(Context.WIFI_SERVICE);
            if (wm == null) return "";
            WifiInfo info = wm.getConnectionInfo();
            if (info == null || info.getSSID() == null) return "";
            String s = info.getSSID().trim();
            if (s.length() >= 2 && s.startsWith("\"") && s.endsWith("\"")) {
                s = s.substring(1, s.length() - 1);
            }
            return s;
        } catch (Exception e) {
            return "";
        }
    }

    private static Intent buildLaunchIntent(Context context) {
        Intent i = new Intent(context, MainActivity.class);
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK
                | Intent.FLAG_ACTIVITY_SINGLE_TOP
                | Intent.FLAG_ACTIVITY_REORDER_TO_FRONT);
        return i;
    }

    private static void launchNow(Context context) {
        try {
            context.startActivity(buildLaunchIntent(context));
        } catch (Exception ignored) {
        }
    }

    private static void scheduleLaunch(Context context, long delayMs) {
        try {
            AlarmManager am = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
            if (am == null) {
                launchNow(context);
                return;
            }
            PendingIntent pi = PendingIntent.getActivity(
                    context,
                    4210,
                    buildLaunchIntent(context),
                    PendingIntent.FLAG_UPDATE_CURRENT);
            am.set(AlarmManager.ELAPSED_REALTIME_WAKEUP, SystemClock.elapsedRealtime() + delayMs, pi);
        } catch (Exception e) {
            launchNow(context);
        }
    }
}
