package com.quadplane.imurate;

public class NativeTest {
    static { System.loadLibrary("imunative"); }
    /** cfg: 0 nice, 1 affMask, 2 busy, 3 adpf, 4 aaudio, 5 aaSpinUs, 6 aaFramesPerCb, 7 canary, 8 canaryAff, 9 dual, 10 dualAff, 11 adpfTargetUs, 12 aaExclusive */
    static native String run(long durMs, int[] cfg, String rawPath);
}
