// Native sensor latency test (v2): ASensorEventQueue with switchable knobs and spike diagnosis.
// Knobs: nice, CPU affinity, busy poll (no ALooper wait), ADPF hint session, read inside an AAudio
// real-time data callback, a second independent receiver (dual), and a 1 ms canary thread.
// Latency = CLOCK_BOOTTIME at receive - event.timestamp (event timestamps are BOOTTIME based).
#define _GNU_SOURCE
#include <jni.h>
#include <android/sensor.h>
#include <android/looper.h>
#include <android/log.h>
#include <aaudio/AAudio.h>
#include <dlfcn.h>
#include <pthread.h>
#include <sched.h>
#include <time.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/resource.h>
#include <sys/syscall.h>

#define TAG "IMURATE"
#define MAXN 400000
#define SPIKE_NS 5000000LL

static int64_t now_boot(void) { struct timespec t; clock_gettime(CLOCK_BOOTTIME, &t); return (int64_t)t.tv_sec * 1000000000LL + t.tv_nsec; }
static int cmpd(const void* a, const void* b) { double x = *(const double*)a, y = *(const double*)b; return (x > y) - (x < y); }
static double pct(double* a, int n, double p) { if (n <= 0) return 0; int i = (int)(p * (n - 1) + 0.5); if (i >= n) i = n - 1; return a[i]; }

typedef struct { int64_t ts, rx; int32_t call; int32_t gap_us; int16_t batch; int8_t type; int8_t cpu; } Ev;

typedef struct {
    const char* name;
    ASensorEventQueue* q;
    ALooper* looper;
    int busy, aff, nice;
    Ev* ev; int n;
    int64_t iters; int32_t calls;            // getEvents calls that returned > 0
    int64_t last_iter;        // busy / callback: time of the previous loop iteration
    int64_t maxgap_since_rx;  // largest iteration gap since the previous non-empty read
    double* gaps; int ngaps;  // per-iteration gaps (busy) or per-callback gaps (aaudio), us
    int64_t t_end;
    volatile int stop;
    // ADPF
    void* hint;
    // aaudio
    int aa_spin_us; int aa_policy; int aa_cpu_first; int64_t aa_cb_count; int aa_aff_done;
} Rcv;

static ASensorManager* g_sm;
static int64_t g_t0;

// ---- ADPF via dlsym (API 33+) ----
typedef void* (*pf_getManager)(void);
typedef void* (*pf_createSession)(void*, const int32_t*, size_t, int64_t);
typedef int (*pf_report)(void*, int64_t);
typedef int (*pf_prefer)(void*, int);
static pf_report g_report;

static void pin(int mask) {
    if (!mask) return;
    cpu_set_t s; CPU_ZERO(&s);
    for (int c = 0; c < 16; c++) if (mask & (1 << c)) CPU_SET(c, &s);
    sched_setaffinity(0, sizeof s, &s);
}

static ASensorEventQueue* make_queue(ALooper* lp) {
    ASensorEventQueue* q = ASensorManager_createEventQueue(g_sm, lp, 1, NULL, NULL);
    int types[2] = {ASENSOR_TYPE_ACCELEROMETER, ASENSOR_TYPE_GYROSCOPE};
    for (int i = 0; i < 2; i++) {
        const ASensor* s = ASensorManager_getDefaultSensor(g_sm, types[i]);
        if (s) ASensorEventQueue_registerSensor(q, s, ASensor_getMinDelay(s), 0);
    }
    return q;
}
static void kill_queue(ASensorEventQueue* q) {
    int types[2] = {ASENSOR_TYPE_ACCELEROMETER, ASENSOR_TYPE_GYROSCOPE};
    for (int i = 0; i < 2; i++) { const ASensor* s = ASensorManager_getDefaultSensor(g_sm, types[i]); if (s) ASensorEventQueue_disableSensor(q, s); }
    ASensorManager_destroyEventQueue(g_sm, q);
}

// One non-blocking read; returns number of events stored.
static int read_once(Rcv* r) {
    ASensorEvent ev[64];
    int64_t t_call = now_boot();
    ssize_t k = ASensorEventQueue_getEvents(r->q, ev, 64);
    if (k <= 0) return 0;
    int64_t rx = now_boot();
    int cpu = sched_getcpu();
    r->calls++;
    for (int j = 0; j < k; j++) {
        if (ev[j].type != ASENSOR_TYPE_ACCELEROMETER && ev[j].type != ASENSOR_TYPE_GYROSCOPE) continue;
        if (r->n >= MAXN) break;
        Ev* e = &r->ev[r->n++];
        e->ts = ev[j].timestamp; e->rx = rx; e->call = r->calls; e->batch = (int16_t)k;
        e->type = (int8_t)ev[j].type; e->cpu = (int8_t)cpu;
        e->gap_us = (int32_t)(r->maxgap_since_rx / 1000);
    }
    r->maxgap_since_rx = 0;
    if (r->hint && g_report) g_report(r->hint, now_boot() - t_call);
    return (int)k;
}

static void iter_mark(Rcv* r) {
    int64_t t = now_boot();
    if (r->last_iter) {
        int64_t g = t - r->last_iter;
        if (g > r->maxgap_since_rx) r->maxgap_since_rx = g;
        // keep a sample of big gaps only plus every 64th to bound memory
        if (r->ngaps < MAXN && (g > 200000 || (++r->iters & 1023) == 0)) r->gaps[r->ngaps++] = g / 1000.0;
    }
    r->last_iter = t;
}

static void loop_rcv(Rcv* r) {
    while (!r->stop && now_boot() < r->t_end) {
        if (r->busy) {
            iter_mark(r);
            read_once(r);
        } else {
            ALooper_pollOnce(100, NULL, NULL, NULL);
            while (read_once(r) > 0) {}
        }
    }
}

// ---- second receiver thread ----
static void* rcv_thread(void* arg) {
    Rcv* r = (Rcv*)arg;
    setpriority(PRIO_PROCESS, (id_t)syscall(SYS_gettid), r->nice);
    pin(r->aff);
    r->looper = ALooper_prepare(ALOOPER_PREPARE_ALLOW_NON_CALLBACKS);
    r->q = make_queue(r->looper);
    loop_rcv(r);
    kill_queue(r->q);
    return NULL;
}

// ---- canary thread: 1 ms absolute sleeps, record overshoot ----
typedef struct { int aff, nice; int64_t t_end; double* over; int64_t* when; int n; int nbig; int64_t* big_t; double* big_v; } Canary;
static void* canary_thread(void* arg) {
    Canary* c = (Canary*)arg;
    setpriority(PRIO_PROCESS, (id_t)syscall(SYS_gettid), c->nice);
    pin(c->aff);
    int64_t tgt = now_boot();
    while (tgt < c->t_end) {
        tgt += 1000000;
        struct timespec ts = {tgt / 1000000000LL, tgt % 1000000000LL};
        clock_nanosleep(CLOCK_BOOTTIME, TIMER_ABSTIME, &ts, NULL);
        int64_t t = now_boot(); int64_t o = t - tgt;
        if (c->n < MAXN) c->over[c->n++] = o / 1e6;
        if (o > 2000000 && c->nbig < 4096) { c->big_t[c->nbig] = tgt; c->big_v[c->nbig] = o / 1e6; c->nbig++; }
        if (o > 1000000) tgt = t;  // do not burst to catch up
    }
    return NULL;
}

// ---- AAudio callback receiver ----
static aaudio_data_callback_result_t aa_cb(AAudioStream* st, void* user, void* audio, int32_t frames) {
    Rcv* r = (Rcv*)user;
    memset(audio, 0, (size_t)frames * AAudioStream_getChannelCount(st) * sizeof(float));
    if (r->aa_cb_count == 0) { r->aa_policy = sched_getscheduler(0); r->aa_cpu_first = sched_getcpu(); }
    if (!r->aa_aff_done && r->aff) { pin(r->aff); r->aa_aff_done = 1; }
    r->aa_cb_count++;
    int64_t t_in = now_boot();
    int k;
    do {
        iter_mark(r);
        k = read_once(r);
    } while (k > 0 || (r->aa_spin_us > 0 && now_boot() - t_in < (int64_t)r->aa_spin_us * 1000));
    return (r->stop || now_boot() >= r->t_end) ? AAUDIO_CALLBACK_RESULT_STOP : AAUDIO_CALLBACK_RESULT_CONTINUE;
}

static int find_ts(Rcv* r, int type, int64_t ts) {
    // events are appended in ts order per type; linear-ish search from a binary search on the merged array is
    // not exact, so do a binary search on rx order (monotone) then scan around.
    int lo = 0, hi = r->n - 1;
    while (lo < hi) { int mid = (lo + hi) / 2; if (r->ev[mid].rx < ts) lo = mid + 1; else hi = mid; }
    for (int i = lo; i < r->n && i < lo + 20000; i++) if (r->ev[i].type == type && r->ev[i].ts == ts) return i;
    return -1;
}

#define OUT(...) do { pos += snprintf(out + pos, (size_t)(cap - pos), __VA_ARGS__); if (pos >= cap) pos = cap - 1; } while (0)

static void stats_rcv(Rcv* r, Rcv* other, Canary* can, int gaps_valid, char* out, int cap, int* ppos, int64_t skip_until) {
    int pos = *ppos;
    // per-sensor latency
    const char* nm[2] = {"Accel", "Gyro"}; int ty[2] = {ASENSOR_TYPE_ACCELEROMETER, ASENSOR_TYPE_GYROSCOPE};
    double* lat = malloc(sizeof(double) * (r->n + 1)); double* all = malloc(sizeof(double) * (r->n + 1)); int na = 0;
    for (int s = 0; s < 2; s++) {
        int m = 0; int64_t tsf = 0, tsl = 0;
        for (int i = 0; i < r->n; i++) if (r->ev[i].type == ty[s] && r->ev[i].ts >= skip_until) {
            if (!m) tsf = r->ev[i].ts; tsl = r->ev[i].ts;
            lat[m++] = (r->ev[i].rx - r->ev[i].ts) * 1e-6; all[na++] = lat[m - 1];
        }
        if (m < 3) { OUT("%s %s n=%d\n", r->name, nm[s], m); continue; }
        qsort(lat, m, sizeof(double), cmpd);
        int c5 = 0, c10 = 0; for (int i = 0; i < m; i++) { if (lat[i] > 5) c5++; if (lat[i] > 10) c10++; }
        OUT("%s %-5s rate=%.1fHz n=%d lat_ms[p50=%.3f p90=%.3f p99=%.3f p99.9=%.3f max=%.2f] >5ms=%d >10ms=%d\n", r->name, nm[s],
            (m - 1) / ((tsl - tsf) * 1e-9), m, pct(lat, m, .5), pct(lat, m, .9), pct(lat, m, .99), pct(lat, m, .999), lat[m - 1], c5, c10);
    }
    qsort(all, na, sizeof(double), cmpd);
    OUT("%s ALL   n=%d lat_ms[p50=%.3f p99=%.3f p99.9=%.3f max=%.2f]\n", r->name, na, pct(all, na, .5), pct(all, na, .99), pct(all, na, .999), na ? all[na - 1] : 0);
    // rx interval histogram (between successive non-empty reads)
    int hb[8] = {0}; const char* hl[8] = {"<0.5", "0.5-1.5", "1.5-2.5", "2.5-3.5", "3.5-5", "5-10", "10-20", ">20"};
    double edges[7] = {0.5, 1.5, 2.5, 3.5, 5, 10, 20};
    double maxiv = 0; int64_t prev = 0; int nb = 0; double bsum = 0; int bmax = 0;
    for (int i = 0; i < r->n; i++) {
        if (r->ev[i].ts < skip_until) continue;
        if (i > 0 && r->ev[i].call == r->ev[i - 1].call) continue;
        if (prev) { double iv = (r->ev[i].rx - prev) * 1e-6; int b = 0; while (b < 7 && iv >= edges[b]) b++; hb[b]++; if (iv > maxiv) maxiv = iv; }
        prev = r->ev[i].rx; nb++; bsum += r->ev[i].batch; if (r->ev[i].batch > bmax) bmax = r->ev[i].batch;
    }
    OUT("%s rxInterval_ms hist:", r->name); for (int b = 0; b < 8; b++) OUT(" %s=%d", hl[b], hb[b]); OUT(" max=%.2f\n", maxiv);
    OUT("%s batch(events/read) mean=%.2f max=%d reads=%d\n", r->name, nb ? bsum / nb : 0, bmax, nb);
    double medgap = 0;
    if (gaps_valid && r->ngaps > 0) {
        qsort(r->gaps, r->ngaps, sizeof(double), cmpd);
        medgap = pct(r->gaps, r->ngaps, .5) / 1000.0;
        int g1 = 0, g3 = 0; for (int i = 0; i < r->ngaps; i++) { if (r->gaps[i] > 1000) g1++; if (r->gaps[i] > 3000) g3++; }
        OUT("%s loopGap_us(sampled) p50=%.1f p99=%.1f max=%.0f >1ms=%d >3ms=%d\n", r->name, pct(r->gaps, r->ngaps, .5), pct(r->gaps, r->ngaps, .99), r->gaps[r->ngaps - 1], g1, g3);
    }
    // spike episodes: group by read call
    int nep = 0, vAPP = 0, vUP = 0, vSYS = 0, vUNK = 0, nspk = 0;
    for (int i = 0; i < r->n; i++) {
        if (r->ev[i].ts < skip_until) continue;
        int64_t L = r->ev[i].rx - r->ev[i].ts;
        if (L <= SPIKE_NS) continue;
        // episode = all events of this read call; take the first (oldest) spike event in it
        int c = r->ev[i].call; int j = i; double maxl = 0; int nin = 0;
        while (j < r->n && r->ev[j].call == c) { double l = (r->ev[j].rx - r->ev[j].ts) * 1e-6; if (l > maxl) maxl = l; if (l > 5) nin++; j++; }
        nspk += nin;
        // also count spike events in following reads? they are separate episodes.
        Ev* e = &r->ev[i];
        double gapms = e->gap_us / 1000.0;
        double l2 = -1;
        if (other) { int k = find_ts(other, e->type, e->ts); if (k >= 0) l2 = (other->ev[k].rx - other->ev[k].ts) * 1e-6; }
        double cmax = 0;
        if (can) for (int k = 0; k < can->nbig; k++) if (can->big_t[k] >= e->ts - 2000000 && can->big_t[k] <= e->rx) if (can->big_v[k] > cmax) cmax = can->big_v[k];
        char v[32] = "";
        if (gaps_valid) strcat(v, gapms >= 0.5 * maxl && gapms > (2.0 > 2 * medgap ? 2.0 : 2 * medgap) ? "APP" : "UP");
        else if (l2 >= 0) strcat(v, l2 > 4.0 ? "UP" : "APP");
        else strcat(v, "?");
        if (cmax > 2.0) strcat(v, "+SYS");
        if (!strncmp(v, "APP", 3)) vAPP++; else if (!strncmp(v, "UP", 2)) vUP++; else vUNK++;
        if (strstr(v, "SYS")) vSYS++;
        if (nep < 40) OUT("%s SPIKE t=%.3fs lat=%.2fms batch=%d spikesInRead=%d loopGap=%.2fms other=%.2fms canary=%.2fms cpu=%d -> %s\n",
                          r->name, (e->ts - g_t0) * 1e-9, maxl, e->batch, nin, gaps_valid ? gapms : -1.0, l2, cmax, e->cpu, v);
        nep++;
        i = j - 1;
    }
    OUT("%s SPIKES events=%d episodes=%d verdict APP=%d UP=%d unknown=%d withSYS=%d\n", r->name, nspk, nep, vAPP, vUP, vUNK, vSYS);
    free(lat); free(all);
    *ppos = pos;
}

static void write_raw(const char* path, Rcv** rs, int nr, Canary* can) {
    if (!path || !*path) return;
    FILE* f = fopen(path, "w"); if (!f) { __android_log_print(ANDROID_LOG_WARN, TAG, "raw open failed %s", path); return; }
    fprintf(f, "rcv,type,ts_ns,rx_ns,call,batch,cpu,gap_us\n");
    for (int k = 0; k < nr; k++) if (rs[k]) for (int i = 0; i < rs[k]->n; i++) { Ev* e = &rs[k]->ev[i]; fprintf(f, "%d,%d,%lld,%lld,%d,%d,%d,%d\n", k, e->type, (long long)e->ts, (long long)e->rx, e->call, e->batch, e->cpu, e->gap_us); }
    if (can) for (int i = 0; i < can->nbig; i++) fprintf(f, "9,0,%lld,%lld,0,0,0,%d\n", (long long)can->big_t[i], (long long)can->big_t[i], (int)(can->big_v[i] * 1000));
    fclose(f);
}

// cfg: 0 nice, 1 affMask, 2 busy, 3 adpf, 4 aaudio, 5 aaSpinUs, 6 aaFramesPerCb, 7 canary, 8 canaryAff, 9 dual, 10 dualAff, 11 adpfTargetUs, 12 aaExclusive
JNIEXPORT jstring JNICALL Java_com_quadplane_imurate_NativeTest_run(JNIEnv* env, jclass cls, jlong durMs, jintArray jcfg, jstring jraw) {
    jint cfg[16] = {0}; (*env)->GetIntArrayRegion(env, jcfg, 0, 13, cfg);
    const char* raw = jraw ? (*env)->GetStringUTFChars(env, jraw, NULL) : NULL;
    int nice = cfg[0], aff = cfg[1], busy = cfg[2], adpf = cfg[3], aa = cfg[4];
    int cap = 65536; char* out = malloc(cap); int pos = 0; out[0] = 0;

    int prio_ok = setpriority(PRIO_PROCESS, (id_t)syscall(SYS_gettid), nice);
    pin(aff);
    g_sm = ASensorManager_getInstanceForPackage("com.quadplane.imurate");
    g_t0 = now_boot();
    int64_t t_end = g_t0 + (int64_t)durMs * 1000000LL;
    int64_t skip_until = g_t0 + 1000000000LL;

    Rcv main_r; memset(&main_r, 0, sizeof main_r);
    main_r.name = "R1"; main_r.busy = busy; main_r.aff = aff; main_r.nice = nice; main_r.t_end = t_end;
    main_r.ev = malloc(sizeof(Ev) * MAXN); main_r.gaps = malloc(sizeof(double) * MAXN);
    main_r.aa_spin_us = cfg[5];

    Rcv dual_r; memset(&dual_r, 0, sizeof dual_r); pthread_t dth;
    if (cfg[9]) {
        dual_r.name = "R2"; dual_r.busy = 0; dual_r.aff = cfg[10]; dual_r.nice = nice; dual_r.t_end = t_end;
        dual_r.ev = malloc(sizeof(Ev) * MAXN); dual_r.gaps = malloc(sizeof(double) * 16);
        pthread_create(&dth, NULL, rcv_thread, &dual_r);
    }
    Canary can; memset(&can, 0, sizeof can); pthread_t cth;
    if (cfg[7]) {
        can.aff = cfg[8]; can.nice = nice; can.t_end = t_end; can.over = malloc(sizeof(double) * MAXN);
        can.big_t = malloc(sizeof(int64_t) * 4096); can.big_v = malloc(sizeof(double) * 4096);
        pthread_create(&cth, NULL, canary_thread, &can);
    }

    main_r.looper = ALooper_prepare(ALOOPER_PREPARE_ALLOW_NON_CALLBACKS);
    main_r.q = make_queue(main_r.looper);

    char adpf_s[160] = "off";
    if (adpf) {
        void* lib = dlopen("libandroid.so", RTLD_NOW);
        pf_getManager gm = lib ? (pf_getManager)dlsym(lib, "APerformanceHint_getManager") : NULL;
        pf_createSession cs = lib ? (pf_createSession)dlsym(lib, "APerformanceHint_createSession") : NULL;
        pf_prefer pp = lib ? (pf_prefer)dlsym(lib, "APerformanceHint_setPreferPowerEfficiency") : NULL;
        g_report = lib ? (pf_report)dlsym(lib, "APerformanceHint_reportActualWorkDuration") : NULL;
        if (gm && cs && !aa) {  // for aaudio the session is created from the callback thread is not possible here; main thread only
            void* mgr = gm();
            int32_t tids[3]; int nt = 0; tids[nt++] = (int32_t)syscall(SYS_gettid);
            int64_t tgt = (cfg[11] > 0 ? cfg[11] : 2000) * 1000LL;
            main_r.hint = mgr ? cs(mgr, tids, nt, tgt) : NULL;
            int pr = (main_r.hint && pp) ? pp(main_r.hint, 0) : -999;
            snprintf(adpf_s, sizeof adpf_s, "session=%s target_us=%lld preferPowerEff(false)=%d", main_r.hint ? "ok" : "FAILED", (long long)(tgt / 1000), pr);
        } else snprintf(adpf_s, sizeof adpf_s, "unavailable(gm=%p cs=%p aa=%d)", (void*)gm, (void*)cs, aa);
    }

    char aa_s[256] = "off";
    if (aa) {
        AAudioStreamBuilder* b = NULL; AAudioStream* st = NULL;
        aaudio_result_t res = AAudio_createStreamBuilder(&b);
        if (res == AAUDIO_OK) {
            AAudioStreamBuilder_setDirection(b, AAUDIO_DIRECTION_OUTPUT);
            AAudioStreamBuilder_setPerformanceMode(b, AAUDIO_PERFORMANCE_MODE_LOW_LATENCY);
            AAudioStreamBuilder_setSharingMode(b, cfg[12] ? AAUDIO_SHARING_MODE_EXCLUSIVE : AAUDIO_SHARING_MODE_SHARED);
            AAudioStreamBuilder_setFormat(b, AAUDIO_FORMAT_PCM_FLOAT);
            AAudioStreamBuilder_setChannelCount(b, 2);
            if (cfg[6] > 0) AAudioStreamBuilder_setFramesPerDataCallback(b, cfg[6]);
            AAudioStreamBuilder_setDataCallback(b, aa_cb, &main_r);
            res = AAudioStreamBuilder_openStream(b, &st);
            AAudioStreamBuilder_delete(b);
        }
        if (res == AAUDIO_OK) {
            AAudioStream_setBufferSizeInFrames(st, AAudioStream_getFramesPerBurst(st) * 2);
            { ASensorEvent junk[64]; while (ASensorEventQueue_getEvents(main_r.q, junk, 64) > 0) {} }
            AAudioStream_requestStart(st);
            while (now_boot() < t_end + 200000000LL && AAudioStream_getState(st) != AAUDIO_STREAM_STATE_STOPPED) usleep(100000);
            main_r.stop = 1;
            AAudioStream_requestStop(st);
            int sm = AAudioStream_getSharingMode(st), pm = AAudioStream_getPerformanceMode(st);
            snprintf(aa_s, sizeof aa_s, "opened sharing=%s perf=%s rate=%d burst=%d framesPerCb=%d bufCap=%d xruns=%d callbacks=%lld cbPolicy=%d(1=FIFO,2=RR,0=OTHER) cbFirstCpu=%d",
                     sm == AAUDIO_SHARING_MODE_EXCLUSIVE ? "EXCLUSIVE(MMAP)" : "SHARED", pm == AAUDIO_PERFORMANCE_MODE_LOW_LATENCY ? "LOW_LATENCY" : "other",
                     AAudioStream_getSampleRate(st), AAudioStream_getFramesPerBurst(st), AAudioStream_getFramesPerDataCallback(st),
                     AAudioStream_getBufferCapacityInFrames(st), AAudioStream_getXRunCount(st), (long long)main_r.aa_cb_count, main_r.aa_policy, main_r.aa_cpu_first);
            AAudioStream_close(st);
        } else snprintf(aa_s, sizeof aa_s, "FAILED %s", AAudio_convertResultToText(res));
    } else {
        loop_rcv(&main_r);
    }
    main_r.stop = 1; dual_r.stop = 1;
    if (cfg[9]) pthread_join(dth, NULL);
    if (cfg[7]) pthread_join(cth, NULL);
    kill_queue(main_r.q);

    OUT("CONFIG dur_ms=%lld nice=%d(%s) aff=0x%x busy=%d adpf=%d aaudio=%d aaSpinUs=%d aaFrames=%d aaExcl=%d canary=%d(aff 0x%x) dual=%d(aff 0x%x)\n",
        (long long)durMs, nice, prio_ok == 0 ? "applied" : "denied", aff, busy, adpf, aa, cfg[5], cfg[6], cfg[12], cfg[7], cfg[8], cfg[9], cfg[10]);
    OUT("ADPF %s\n", adpf_s);
    OUT("AAUDIO %s\n", aa_s);
    stats_rcv(&main_r, cfg[9] ? &dual_r : NULL, cfg[7] ? &can : NULL, busy || aa, out, cap, &pos, skip_until);
    if (cfg[9]) stats_rcv(&dual_r, &main_r, cfg[7] ? &can : NULL, 0, out, cap, &pos, skip_until);
    if (cfg[7] && can.n > 2) {
        int big2 = can.nbig; qsort(can.over, can.n, sizeof(double), cmpd);
        OUT("CANARY n=%d overshoot_ms p50=%.3f p99=%.3f p99.9=%.3f max=%.2f >2ms=%d\n", can.n, pct(can.over, can.n, .5), pct(can.over, can.n, .99), pct(can.over, can.n, .999), can.over[can.n - 1], big2);
    }
    Rcv* rs[2] = {&main_r, cfg[9] ? &dual_r : NULL};
    write_raw(raw, rs, 2, cfg[7] ? &can : NULL);
    if (raw) (*env)->ReleaseStringUTFChars(env, jraw, raw);
    jstring js = (*env)->NewStringUTF(env, out);
    free(out);
    return js;
}
