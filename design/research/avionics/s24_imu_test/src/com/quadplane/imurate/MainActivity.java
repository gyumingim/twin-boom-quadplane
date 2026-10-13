package com.quadplane.imurate;

import android.app.Activity;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.Process;
import android.os.SystemClock;
import android.util.Log;
import android.view.WindowManager;
import android.widget.ScrollView;
import android.widget.TextView;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/** Measures delivered sensor event rate and timing jitter at SENSOR_DELAY_FASTEST (samplingPeriodUs = 0). */
public class MainActivity extends Activity {
    static final String TAG = "IMURATE";
    static final int[] TYPES = {Sensor.TYPE_ACCELEROMETER, Sensor.TYPE_GYROSCOPE, Sensor.TYPE_GYROSCOPE_UNCALIBRATED,
            Sensor.TYPE_ACCELEROMETER_UNCALIBRATED, Sensor.TYPE_GAME_ROTATION_VECTOR, Sensor.TYPE_ROTATION_VECTOR,
            Sensor.TYPE_PRESSURE, Sensor.TYPE_MAGNETIC_FIELD, Sensor.TYPE_LINEAR_ACCELERATION};
    static final long DURATION_MS = 15000;

    SensorManager sm;
    HandlerThread thread;
    final List<Rec> recs = new ArrayList<>();
    TextView tv;
    Streamer streamer;

    @Override protected void onDestroy() { if (streamer != null) streamer.stop(); super.onDestroy(); }

    static class Rec implements SensorEventListener {
        final Sensor s; final long[] ts = new long[400000]; final long[] rx = new long[400000]; int n = 0;
        Rec(Sensor s) { this.s = s; }
        @Override public void onSensorChanged(SensorEvent e) {
            if (n < ts.length) { ts[n] = e.timestamp; rx[n] = SystemClock.elapsedRealtimeNanos(); n++; }
        }
        @Override public void onAccuracyChanged(Sensor sensor, int accuracy) {}
    }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        tv = new TextView(this); tv.setTextSize(11); tv.setTypeface(android.graphics.Typeface.MONOSPACE);
        ScrollView sv = new ScrollView(this); sv.addView(tv); setContentView(sv);
        sm = (SensorManager) getSystemService(SENSOR_SERVICE);
        if (getIntent().getBooleanExtra("native", false)) {
            android.content.Intent it = getIntent();
            final int[] cfg = new int[16];
            cfg[0] = it.getIntExtra("nice", -10);
            cfg[1] = it.getIntExtra("affinity", 0);
            cfg[2] = it.getBooleanExtra("busy", false) ? 1 : 0;
            cfg[3] = it.getBooleanExtra("adpf", false) ? 1 : 0;
            cfg[4] = it.getBooleanExtra("aaudio", false) ? 1 : 0;
            cfg[5] = it.getIntExtra("aaspin", 0);
            cfg[6] = it.getIntExtra("aaframes", 0);
            cfg[7] = it.getBooleanExtra("canary", false) ? 1 : 0;
            cfg[8] = it.getIntExtra("canaryaff", 0);
            cfg[9] = it.getBooleanExtra("dual", false) ? 1 : 0;
            cfg[10] = it.getIntExtra("dualaff", 0);
            cfg[11] = it.getIntExtra("adpftarget", 2000);
            cfg[12] = it.getBooleanExtra("aaexcl", true) ? 1 : 0;
            final long dur = it.getLongExtra("dur", DURATION_MS);
            final String name = it.getStringExtra("name") == null ? "run" : it.getStringExtra("name");
            boolean sustained = it.getBooleanExtra("sustained", false);
            android.os.PowerManager pm = (android.os.PowerManager) getSystemService(POWER_SERVICE);
            final String sus = "SUSTAINED requested=" + sustained + " supported=" + pm.isSustainedPerformanceModeSupported();
            if (sustained) getWindow().setSustainedPerformanceMode(true);
            java.io.File dir = getExternalFilesDir(null);
            final String raw = dir == null ? "" : new java.io.File(dir, name + ".csv").getAbsolutePath();
            tv.setText("native test " + name + "... keep still");
            new Thread(() -> {
                Log.i(TAG, "RESULT NAME " + name + " " + sus);
                String r = NativeTest.run(dur, cfg, raw);
                for (String l : r.split("\n")) Log.i(TAG, "RESULT " + l);
                Log.i(TAG, "RESULT RAW " + raw);
                Log.i(TAG, "DONE");
                runOnUiThread(() -> tv.setText(sus + "\n" + r));
            }, "imu-main").start();
            return;
        }
        if (getIntent().getBooleanExtra("direct", false)) {
            tv.setText("SensorDirectChannel test (15 s per sensor)... keep still");
            new Thread(() -> { String r = DirectTest.run(sm, DURATION_MS); Log.i(TAG, "DONE"); runOnUiThread(() -> tv.setText(r)); }).start();
            return;
        }
        if (getIntent().getBooleanExtra("stream", false)) {
            streamer = new Streamer(sm); streamer.start();
            tv.setText("IMU stream mode | TCP 127.0.0.1:" + Streamer.PORT + " | keep this screen on");
            return;
        }
        StringBuilder info = new StringBuilder("IMU rate test (" + DURATION_MS / 1000 + " s, FASTEST)\n");
        for (Sensor s : sm.getSensorList(Sensor.TYPE_ALL)) {
            String line = String.format("SENSOR type=%d name=%s vendor=%s minDelay_us=%d maxDelay_us=%d fifoMax=%d highestDirect=%d",
                    s.getType(), s.getName(), s.getVendor(), s.getMinDelay(), s.getMaxDelay(), s.getFifoMaxEventCount(),
                    s.getHighestDirectReportRateLevel());
            Log.i(TAG, line);
        }
        thread = new HandlerThread("imu", Process.THREAD_PRIORITY_URGENT_DISPLAY); thread.start();
        Handler h = new Handler(thread.getLooper());
        for (int t : TYPES) {
            Sensor s = sm.getDefaultSensor(t);
            if (s == null) { info.append("type ").append(t).append(": none\n"); continue; }
            Rec r = new Rec(s); recs.add(r);
            sm.registerListener(r, s, 0, h);
            info.append(String.format("%s (minDelay %d us = %.0f Hz max)\n", s.getName(), s.getMinDelay(),
                    s.getMinDelay() > 0 ? 1e6 / s.getMinDelay() : 0.0));
        }
        info.append("\nmeasuring... keep the phone still, screen on\n");
        tv.setText(info);
        new Handler(getMainLooper()).postDelayed(this::finishTest, DURATION_MS + 2000);
    }

    static double pct(double[] a, double p) { if (a.length == 0) return 0; return a[Math.min(a.length - 1, (int) (p * (a.length - 1)))]; }

    void finishTest() {
        for (Rec r : recs) sm.unregisterListener(r);
        StringBuilder out = new StringBuilder();
        for (Rec r : recs) {
            // drop first 1 s (warm-up)
            int start = 0; while (start < r.n && r.ts[start] - r.ts[0] < 1_000_000_000L) start++;
            int m = r.n - start;
            String head = String.format("%-34s", r.s.getName().length() > 34 ? r.s.getName().substring(0, 34) : r.s.getName());
            if (m < 3) { out.append(head).append(" events=").append(r.n).append("\n"); continue; }
            double span = (r.ts[r.n - 1] - r.ts[start]) * 1e-9;
            double rate = (m - 1) / span;
            double[] dt = new double[m - 1]; double[] lat = new double[m];
            for (int i = 0; i < m - 1; i++) dt[i] = (r.ts[start + i + 1] - r.ts[start + i]) * 1e-6;
            for (int i = 0; i < m; i++) lat[i] = (r.rx[start + i] - r.ts[start + i]) * 1e-6;
            Arrays.sort(dt); Arrays.sort(lat);
            String line = String.format("%s rate=%.1fHz n=%d dt_ms[p50=%.3f p99=%.3f max=%.3f min=%.3f] deliveryLatency_ms[p50=%.2f p99=%.2f max=%.2f]",
                    head, rate, m, pct(dt, .5), pct(dt, .99), dt[dt.length - 1], dt[0], pct(lat, .5), pct(lat, .99), lat[lat.length - 1]);
            Log.i(TAG, "RESULT " + line);
            out.append(line).append("\n");
        }
        Log.i(TAG, "DONE");
        tv.setText(tv.getText() + "\nRESULTS\n" + out);
    }
}
