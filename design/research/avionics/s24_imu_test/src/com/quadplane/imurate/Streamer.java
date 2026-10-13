package com.quadplane.imurate;

import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.Process;
import android.os.SystemClock;
import android.util.Log;
import java.io.BufferedOutputStream;
import java.io.OutputStream;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ArrayBlockingQueue;

/** Streams every sensor event as a text line over TCP 127.0.0.1:8766 (reach it from the PC with `adb forward`). */
public class Streamer implements SensorEventListener {
    static final String TAG = "IMURATE";
    static final int PORT = 8766;
    static final int[] TYPES = {Sensor.TYPE_ACCELEROMETER, Sensor.TYPE_GYROSCOPE, Sensor.TYPE_GAME_ROTATION_VECTOR,
            Sensor.TYPE_PRESSURE, Sensor.TYPE_MAGNETIC_FIELD};
    final SensorManager sm;
    final ArrayBlockingQueue<String> q = new ArrayBlockingQueue<>(20000);
    HandlerThread ht;
    volatile boolean running;
    volatile long dropped;

    Streamer(SensorManager sm) { this.sm = sm; }

    void start() {
        running = true;
        ht = new HandlerThread("imu", Process.THREAD_PRIORITY_URGENT_DISPLAY); ht.start();
        Handler h = new Handler(ht.getLooper());
        for (int t : TYPES) { Sensor s = sm.getDefaultSensor(t); if (s != null) sm.registerListener(this, s, 0, h); }
        new Thread(this::serve, "tcp").start();
    }

    void stop() { running = false; sm.unregisterListener(this); if (ht != null) ht.quitSafely(); }

    @Override public void onSensorChanged(SensorEvent e) {
        long rx = SystemClock.elapsedRealtimeNanos();
        StringBuilder b = new StringBuilder(96);
        b.append(e.sensor.getType()).append(',').append(e.timestamp).append(',').append(rx);
        for (float v : e.values) b.append(',').append(v);
        b.append('\n');
        if (!q.offer(b.toString())) dropped++;
    }

    @Override public void onAccuracyChanged(Sensor sensor, int accuracy) {}

    void serve() {
        try (ServerSocket ss = new ServerSocket(PORT, 1, InetAddress.getByName("127.0.0.1"))) {
            while (running) {
                try (Socket c = ss.accept()) {
                    c.setTcpNoDelay(true);
                    Log.i(TAG, "client connected");
                    q.clear();
                    OutputStream out = new BufferedOutputStream(c.getOutputStream(), 1 << 16);
                    while (running) {
                        String first = q.take();
                        out.write(first.getBytes(StandardCharsets.US_ASCII));
                        String s;
                        while ((s = q.poll()) != null) out.write(s.getBytes(StandardCharsets.US_ASCII));
                        out.flush();
                    }
                } catch (Exception ex) { Log.i(TAG, "client gone: " + ex); }
            }
        } catch (Exception ex) { Log.e(TAG, "server error", ex); }
    }
}
