#!/usr/bin/env bash
# design/sim/run_all.sh — SITL 전체 재현 (WSL Ubuntu 22.04 에서 실행)
#   1) ArduPilot Plane-4.7.1 받기·패치·빌드 (처음 한 번)   2) 모델·파라미터 만들기   3) 시나리오   4) 분석
# 쓰는 법:  bash design/sim/run_all.sh [--setup]
set -e
SIM="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SIM/../.." && pwd)"
export AP_DIR="${AP_DIR:-$HOME/ap471}"
export RUN_DIR="${RUN_DIR:-$HOME/qpsim_runs}"

if [ "$1" = "--setup" ] || [ ! -x "$AP_DIR/build/sitl/bin/arduplane" ]; then
  if [ ! -d "$AP_DIR" ]; then
    git clone --branch Plane-4.7.1 --depth 1 https://github.com/ArduPilot/ardupilot.git "$AP_DIR"
    (cd "$AP_DIR" && git submodule update --init --recursive --depth 1)
  fi
  (cd "$AP_DIR" && (git apply --check "$SIM/patches/sim_plane_pusher.patch" 2>/dev/null && git apply "$SIM/patches/sim_plane_pusher.patch" || echo "patch already applied?"))
  # 의존성: Tools/environment_install/install-prereqs-ubuntu.sh -y  (pymavlink, MAVProxy, empy, future)
  (cd "$AP_DIR" && ./waf configure --board sitl && ./waf plane)
fi

# 2) 설계값 → 모델 · 파라미터 (node, numpy 필요. Windows 쪽에서 돌려도 같음)
(cd "$ROOT" && node design/sim/tools/extract_design.js && python3 design/sim/tools/make_model.py && python3 design/sim/tools/make_params.py)

# 3) 시나리오 (lockstep, --speedup 10)
mkdir -p "$RUN_DIR"
cd "$SIM/scenarios"
python3 -u s1_hover.py "$RUN_DIR/s1_result.json"
python3 -u s2_mission.py "$RUN_DIR/s2_result.json"
python3 -u s3_failsafe.py all
python3 -u s6_margins.py

# 4) 분석 → design/sim/results
python3 "$SIM/tools/analyze.py" "$RUN_DIR" "$SIM/results"

# 5) S7 천이 재시험 (2026-10-09): 맨 다리 9.05 kg / 다리 덮개 + 엘보·발 다듬기 9.138 kg (+88 g) × 만충 25.2 V / 21 V 고정
(cd "$ROOT" && node design/sim/tools/extract_design.js --in '{"mVtol":9.05}' --out design/sim/data/design_inputs_bare.json             && node design/sim/tools/extract_design.js --in '{"mVtol":9.138}' --legtrim --out design/sim/data/design_inputs_fair.json)
for v in bare fair; do (cd "$SIM" && SIM_VARIANT=$v python3 tools/make_model.py && SIM_VARIANT=$v python3 tools/make_params.py); done
cd "$SIM/scenarios"
for v in bare fair; do for u in 25 21; do python3 -u s7_transition.py $v $u; done; done
python3 "$SIM/tools/analyze_s7.py" "$RUN_DIR" "$SIM/results"

# 6) rev3.8 S7 (2026-10-11, SITL_REPORT 7장): 지금 computeDesign 기본값 (9.25 kg) × 만충 / 21 V
(cd "$ROOT" && node design/sim/tools/extract_design.js --out design/sim/data/design_inputs_r38.json)
(cd "$SIM" && SIM_VARIANT=r38 python3 tools/make_model.py && SIM_VARIANT=r38 python3 tools/make_params.py)
cd "$SIM/scenarios"
for u in 25 21; do python3 -u s7_transition.py r38 $u; done
# 비교 기준 r37a: git show 7c8f70e~1:design/airframe_design.html, design/modules/flight.js 를 임시 폴더 (design/…, design/sim/tools/extract_design.js 복사) 에 두고
#   node <임시>/design/sim/tools/extract_design.js --out design/sim/data/design_inputs_r37a.json → SIM_VARIANT=r37a make_model/make_params → s7_transition.py r37a 25|21
python3 "$SIM/tools/analyze_s7.py" "$RUN_DIR" "$SIM/results"
