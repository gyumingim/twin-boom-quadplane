#!/bin/sh
# APC 공식 성능 파일 받기 (scripts/apc/ 에 저장, git 제외). 쓰는 법: sh fetch_apc.sh
cd "$(dirname "$0")"; mkdir -p apc
for p in 11x10E 12x6E 12x8E 12x10E 12x12E 13x8E 13x10E 13x65E 14x7E 14x10E 14x12E 15x8E 15x10E 16x8E 17x10E; do
  curl -s -m 30 -o apc/PER3_$p.dat "https://www.apcprop.com/files/PER3_$p.dat"; done
