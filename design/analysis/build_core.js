/* build_core.js — airframe_design.html 의 계산 부분(computeDesign 등)만 잘라 design_core.js 로 저장.
   사용: node build_core.js        (airframe_design.html 이 바뀌면 다시 실행)
   node 에서 require('./design_core_loader') 로 바로 불러 쓸 수도 있음 (항상 최신 html 에서 직접 읽음). */
'use strict';
const fs = require('fs'), path = require('path');
const SRC = path.join(__dirname, '..', 'airframe_design.html');
const START = '<script>', END_MARK = '/* ===================== 공용 형상 생성';

function extractCore(html) {
  const i0 = html.indexOf(START);
  if (i0 < 0) throw new Error('<script> 를 찾지 못함');
  let i1 = html.indexOf(END_MARK, i0);
  if (i1 < 0) i1 = html.indexOf('</script>', i0);   // 표시가 없으면 스크립트 전체 (DOM 코드 포함일 수 있음)
  let js = html.slice(i0 + START.length, i1).replace(/^\s*"use strict";/, '');
  return js;
}
/** html 문자열 → {computeDesign, autoMass, SD7062, naca00} (node 전용) */
function loadFromHtml(html) {
  const js = extractCore(html);
  const fn = new Function(js + '\nreturn {computeDesign, autoMass, SD7062, naca00};');
  return fn();
}
function load() { return loadFromHtml(fs.readFileSync(SRC, 'utf8')); }

if (require.main === module) {
  const js = extractCore(fs.readFileSync(SRC, 'utf8'));
  const out = '/* 자동 생성: node build_core.js — airframe_design.html 의 계산 코드 사본 (' + new Date().toISOString() + ') */\n' +
    'var DesignCore=(function(){\n' + js + '\nreturn {computeDesign, autoMass, SD7062, naca00};\n})();\n';
  fs.writeFileSync(path.join(__dirname, 'design_core.js'), out, 'utf8');
  console.log('design_core.js 작성:', out.length, 'bytes');
}
module.exports = { extractCore, loadFromHtml, load };
