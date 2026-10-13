package com.quadplane.imurate;

import android.hardware.Sensor;
import android.hardware.SensorDirectChannel;
import android.hardware.SensorManager;
import android.os.MemoryFile;
import android.os.Process;
import android.os.SystemClock;
import android.util.Log;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.Arrays;
import java.util.concurrent.locks.LockSupport;

/** Measures SensorDirectChannel (shared memory) delivery: poll the ring every ~50 us, record when each new event is seen. */
public class DirectTest {
    static final String TAG = "IMURATE";
    static final int EV = 104, SLOTS = 256;   // sensors_event_t direct-report layout (104 bytes)

    static String run(SensorManager sm, long durMs) {
        StringBuilder out = new StringBuilder();
        int[] types = {Sensor.TYPE_ACCELEROMETER, Sensor.TYPE_GYROSCOPE};
        for (int type : types) {
            Sensor s = sm.getDefaultSensor(type);
            if (s == null) continue;
            String name = s.getName();
            if (!s.isDirectChannelTypeSupported(SensorDirectChannel.TYPE_MEMORY_FILE)) {
                String l = "DIRECT " + name + " : MEMORY_FILE direct channel NOT supported (highest level " + s.getHighestDirectReportRateLevel() + ")";
                Log.i(TAG, "RESULT " + l); out.append(l).append('\n'); continue;
            }
            int level = s.getHighestDirectReportRateLevel();
            MemoryFile mf = null; SensorDirectChannel ch = null;
            try {
                mf = new MemoryFile("imu_direct", EV * SLOTS);
                ch = sm.createDirectChannel(mf);
                int token = ch.configure(s, level);
                if (token <= 0) { String l = "DIRECT " + name + " : configure failed level " + level; Log.i(TAG, "RESULT " + l); out.append(l).append('\n'); continue; }
                Process.setThreadPriority(Process.THREAD_PRIORITY_URGENT_DISPLAY);
                byte[] buf = new byte[EV * SLOTS];
                ByteBuffer bb = ByteBuffer.wrap(buf).order(ByteOrder.LITTLE_ENDIAN);
                long[] ts = new long[200000], rx = new long[200000]; int n = 0;
                long lastCounter = 0, lastTs = 0;
                long t0 = SystemClock.elapsedRealtime();
                while (SystemClock.elapsedRealtime() - t0 < durMs && n < ts.length) {
                    mf.readBytes(buf, 0, 0, buf.length);
                    long now = SystemClock.elapsedRealtimeNanos();
                    // collect slots with counter > lastCounter, in counter order
                    long best = lastCounter;
                    for (int k = 0; k < 4 * SLOTS; k++) {           // bounded scan for next counters
                        boolean found = false;
                        for (int i = 0; i < SLOTS; i++) {
                            int off = i * EV;
                            if (bb.getInt(off) != EV || bb.getInt(off + 4) != token) continue;
                            long c = bb.getInt(off + 12) & 0xffffffffL;
                            if (c == best + 1) {
                                long t = bb.getLong(off + 16);
                                if (t != lastTs) { ts[n] = t; rx[n] = now; n++; lastTs = t; }
                                best = c; found = true; break;
                            }
                        }
                        if (!found) break;
                    }
                    if (best == lastCounter && lastCounter == 0) {   // first pass: sync to newest counter
                        for (int i = 0; i < SLOTS; i++) { int off = i * EV; if (bb.getInt(off) == EV) best = Math.max(best, bb.getInt(off + 12) & 0xffffffffL); }
                    }
                    lastCounter = best;
                    LockSupport.parkNanos(50_000);
                }
                ch.configure(s, SensorDirectChannel.RATE_STOP);
                int start = 0; while (start < n && ts[start] - ts[0] < 1_000_000_000L) start++;
                int m = n - start;
                String l;
                if (m < 3) l = "DIRECT " + name + " level=" + level + " events=" + n;
                else {
                    double span = (ts[n - 1] - ts[start]) * 1e-9, rate = (m - 1) / span;
                    double[] dt = new double[m - 1], lat = new double[m];
                    for (int i = 0; i < m - 1; i++) dt[i] = (ts[start + i + 1] - ts[start + i]) * 1e-6;
                    for (int i = 0; i < m; i++) lat[i] = (rx[start + i] - ts[start + i]) * 1e-6;
                    Arrays.sort(dt); Arrays.sort(lat);
                    l = String.format("DIRECT %-28s level=%d rate=%.1fHz n=%d dt_ms[p50=%.3f max=%.3f] deliveryLatency_ms[p50=%.2f p99=%.2f max=%.2f]",
                            name, level, rate, m, MainActivity.pct(dt, .5), dt[dt.length - 1], MainActivity.pct(lat, .5), MainActivity.pct(lat, .99), lat[lat.length - 1]);
                }
                Log.i(TAG, "RESULT " + l); out.append(l).append('\n');
            } catch (Exception e) {
                String l = "DIRECT " + name + " : error " + e; Log.i(TAG, "RESULT " + l); out.append(l).append('\n');
            } finally {
                if (ch != null) ch.close();
                if (mf != null) mf.close();
            }
        }
        return out.toString();
    }
}
