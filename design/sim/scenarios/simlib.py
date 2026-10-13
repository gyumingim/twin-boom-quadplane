#!/usr/bin/env python3
"""design/sim/scenarios/simlib.py — ArduPlane SITL 실행 + pymavlink 조작 도우미 (WSL Ubuntu 에서 실행)

환경변수:
  AP_DIR   ArduPilot 4.7.1 체크아웃 (기본 ~/ap471, design/sim/patches/sim_plane_pusher.patch 적용 후 ./waf plane)
  RUN_DIR  실행 폴더 (기본 ~/qpsim_runs) — 시나리오마다 하위 폴더, DataFlash 로그는 그 안 logs/
"""
import os, sys, time, math, subprocess, shutil, signal, json
from pymavlink import mavutil

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.dirname(HERE)
AP_DIR = os.path.expanduser(os.environ.get('AP_DIR', '~/ap471'))
RUN_DIR = os.path.expanduser(os.environ.get('RUN_DIR', '~/qpsim_runs'))
MODEL = os.path.join(SIM, 'model', 'twinboom_quadplane.json')
DEFAULTS = [os.path.join(AP_DIR, 'Tools/autotest/default_params/quadplane.parm'),
            os.path.join(SIM, 'params', 'twinboom_flightjs.parm'),
            os.path.join(SIM, 'params', 'sitl_overrides.parm')]
HOME = (36.0, 127.5, 50.0, 0.0)   # 임의의 평지 (위도, 경도, 고도 m, 기수 방위)


class Sim:
    def __init__(self, name, speedup=10, extra_defaults=(), model=MODEL, home=HOME):
        self.name = name
        self.dir = os.path.join(RUN_DIR, name)
        shutil.rmtree(self.dir, ignore_errors=True)
        os.makedirs(self.dir)
        # SITL 은 경로에 쉼표가 있으면 안 되므로 모델·파라미터를 실행 폴더로 복사
        mdl = os.path.join(self.dir, 'model.json'); shutil.copy(model, mdl)
        dfl = []
        for i, f in enumerate(list(DEFAULTS) + list(extra_defaults)):
            d = os.path.join(self.dir, 'd%02d.parm' % i); shutil.copy(f, d); dfl.append(d)
        cmd = [os.path.join(AP_DIR, 'build/sitl/bin/arduplane'), '--model', 'quadplane:model.json', '--speedup', str(speedup),  # 모델: 절대 경로는 AP_Filesystem 에서 실패 → 실행 폴더 기준 상대 경로
               '--defaults', ','.join(dfl), '-I0', '--home', '%f,%f,%f,%f' % home, '--wipe']
        self.log = open(os.path.join(self.dir, 'sitl_stdout.txt'), 'w')
        self.proc = subprocess.Popen(cmd, cwd=self.dir, stdout=self.log, stderr=subprocess.STDOUT, preexec_fn=os.setsid)
        time.sleep(1.0)
        self.m = mavutil.mavlink_connection('tcp:127.0.0.1:5760', source_system=255, retries=60)
        self.m.wait_heartbeat(timeout=60)
        self.texts = []
        self.t_boot = 0.0
        self.state = {}
        self.m.mav.request_data_stream_send(self.m.target_system, self.m.target_component, mavutil.mavlink.MAV_DATA_STREAM_ALL, 10, 1)

    # ------------------------------------------------------------ 기본
    def pump(self, timeout=0.05):
        """메시지를 읽어 state 를 갱신. 마지막 메시지 반환"""
        msg = self.m.recv_match(blocking=True, timeout=timeout)
        while msg is not None:
            t = msg.get_type()
            self.state[t] = msg
            if hasattr(msg, 'time_boot_ms'):
                self.t_boot = msg.time_boot_ms / 1000.0
            if t == 'STATUSTEXT':
                self.texts.append((round(self.t_boot, 2), msg.text))
                print('  [%7.1f] %s' % (self.t_boot, msg.text), flush=True)
            msg = self.m.recv_match(blocking=False)
        return msg

    def wait(self, sim_seconds, cond=None, every=None):
        t_end = self.t_boot + sim_seconds
        last = 0
        while self.t_boot < t_end:
            self.pump()
            if self.t_boot - getattr(self, '_rc_t', -1) > 0.3:   # RC_OVERRIDE_TIME 3 s 안에 계속 다시 보냄
                self._rc_t = self.t_boot; self.rc_refresh()
            if every and self.t_boot - last >= every:
                last = self.t_boot; every_cb = every
                self.status()
            if cond is not None and cond(self):
                return True
        return cond is None

    def status(self):
        h = self.state.get('VFR_HUD'); md = self.mode()
        if h:
            print('  t=%6.1f mode=%-10s alt=%6.1f aspd=%5.1f gspd=%5.1f thr=%3d climb=%5.2f' % (self.t_boot, md, self.rel_alt(), h.airspeed, h.groundspeed, h.throttle, h.climb), flush=True)

    def mode(self):
        hb = self.state.get('HEARTBEAT')
        if hb is None: return '?'
        return mavutil.mode_string_v10(hb)

    def rel_alt(self):
        g = self.state.get('GLOBAL_POSITION_INT')
        return g.relative_alt / 1000.0 if g else float('nan')

    def airspeed(self):
        h = self.state.get('VFR_HUD'); return h.airspeed if h else float('nan')

    def dist_home(self):
        g = self.state.get('GLOBAL_POSITION_INT')
        if not g: return float('nan')
        dn = (g.lat / 1e7 - HOME[0]) * 111320.0
        de = (g.lon / 1e7 - HOME[1]) * 111320.0 * math.cos(math.radians(HOME[0]))
        return math.hypot(dn, de)

    def armed(self):
        hb = self.state.get('HEARTBEAT')
        return bool(hb and hb.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)

    def set_param(self, name, value):
        for _ in range(5):
            self.m.mav.param_set_send(self.m.target_system, self.m.target_component, name.encode(), float(value), mavutil.mavlink.MAV_PARAM_TYPE_REAL32)
            t0 = time.time()
            while time.time() - t0 < 2:
                msg = self.m.recv_match(type='PARAM_VALUE', blocking=True, timeout=0.2)
                self.rc_refresh()
                if msg and msg.param_id.strip('\x00') == name:
                    return msg.param_value
        print('  !! set_param 실패', name)

    def get_param(self, name):
        for _ in range(5):
            self.m.mav.param_request_read_send(self.m.target_system, self.m.target_component, name.encode(), -1)
            t0 = time.time()
            while time.time() - t0 < 2:
                msg = self.m.recv_match(type='PARAM_VALUE', blocking=True, timeout=0.2)
                self.rc_refresh()
                if msg and msg.param_id.strip('\x00') == name:
                    return msg.param_value
        return None

    def set_mode(self, mode):
        mid = self.m.mode_mapping()[mode]
        for _ in range(20):
            self.m.mav.set_mode_send(self.m.target_system, mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, mid)
            self.wait(0.5)
            if self.mode() == mode:
                return True
        print('  !! 모드 변경 실패', mode); return False

    def rc(self, **ch):
        """rc(ch3=1500, ch1=1500 ...) — 0 이면 해제"""
        vals = [65535] * 18
        for k, v in ch.items():
            vals[int(k[2:]) - 1] = v
        self.rc_vals = vals; self._rc_t = self.t_boot
        self.m.mav.rc_channels_override_send(self.m.target_system, self.m.target_component, *vals[:18])

    def rc_release(self):
        self.rc_vals = None
        self.m.mav.rc_channels_override_send(self.m.target_system, self.m.target_component, *([0] * 18))

    def rc_refresh(self):
        if getattr(self, 'rc_vals', None):
            self.m.mav.rc_channels_override_send(self.m.target_system, self.m.target_component, *self.rc_vals[:18])

    def wait_ready(self, timeout=180):
        """GPS·EKF 준비 (사전 점검 통과) 까지"""
        t0 = time.time()
        if not getattr(self, 'rc_vals', None):
            self.rc(ch1=1500, ch2=1500, ch3=1000, ch4=1500, ch8=1100)
        while time.time() - t0 < timeout:
            self.pump(0.1)
            if self.t_boot - getattr(self, '_rc_t', -1) > 0.3:
                self._rc_t = self.t_boot; self.rc_refresh()
            ss = self.state.get('SYS_STATUS')
            ek = self.state.get('EKF_STATUS_REPORT')
            gps = self.state.get('GPS_RAW_INT')
            if ss and gps and gps.fix_type >= 3 and ek and (ek.flags & 0x10) and self.t_boot > 25:
                if ss.onboard_control_sensors_health & mavutil.mavlink.MAV_SYS_STATUS_PREARM_CHECK:
                    return True
        print('  !! 준비 시간 초과'); return False

    def arm(self, timeout=60):
        t0 = time.time()
        while time.time() - t0 < timeout:
            self.m.mav.command_long_send(self.m.target_system, self.m.target_component, mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 0, 1, 0, 0, 0, 0, 0, 0)
            self.wait(1.0)
            if self.armed():
                return True
        print('  !! 시동 실패'); return False

    def cmd(self, command, *p):
        p = list(p) + [0] * (7 - len(p))
        self.m.mav.command_long_send(self.m.target_system, self.m.target_component, command, 0, *p)

    # ------------------------------------------------------------ 임무
    def upload_mission(self, items):
        """items: (command, p1, p2, p3, p4, lat, lon, alt) — 0 번 home 자리 자동"""
        mav = self.m.mav
        full = [(mavutil.mavlink.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, HOME[0], HOME[1], 0)] + list(items)
        mav.mission_count_send(self.m.target_system, self.m.target_component, len(full), 0)
        sent = set()
        t0 = time.time()
        while time.time() - t0 < 30:
            msg = self.m.recv_match(type=['MISSION_REQUEST', 'MISSION_REQUEST_INT', 'MISSION_ACK'], blocking=True, timeout=1)
            if msg is None: continue
            if msg.get_type() == 'MISSION_ACK':
                print('  mission ack', msg.type); return msg.type == 0
            s = msg.seq
            c, p1, p2, p3, p4, lat, lon, alt = full[s]
            frame = mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT if s > 0 else mavutil.mavlink.MAV_FRAME_GLOBAL_INT
            mav.mission_item_int_send(self.m.target_system, self.m.target_component, s, frame, c, 0, 1, p1, p2, p3, p4,
                                      int(lat * 1e7), int(lon * 1e7), alt, 0)
            sent.add(s)
        return False

    def close(self):
        try:
            self.m.close()
        except Exception:
            pass
        try:
            os.killpg(os.getpgid(self.proc.pid), signal.SIGTERM)
            self.proc.wait(10)
        except Exception:
            pass
        self.log.close()

    def latest_log(self):
        d = os.path.join(self.dir, 'logs')
        bins = sorted([f for f in os.listdir(d) if f.endswith('.BIN')]) if os.path.isdir(d) else []
        return os.path.join(d, bins[-1]) if bins else None


def offset(north_m, east_m):
    lat = HOME[0] + north_m / 111320.0
    lon = HOME[1] + east_m / (111320.0 * math.cos(math.radians(HOME[0])))
    return lat, lon
