"""materials.py — FEA 재료 가정 (TRACK D, design/fea 전용). 단위: N, mm, MPa, t(톤), s.

모든 값은 보수적으로 고른 '설계 가정'이다. 출처는 각 항목 src 에 적었다. 측정한 값이 아니다.
"""

CARBON_TUBE = {
    # 프로젝트 기준 (computeDesign CF): E 70 GPa, 허용 350 MPa (극한). 판매처 값보다 낮게 잡은 보수 값.
    "E": 70000.0, "G": 4600.0 * 1.0, "nu": 0.3, "rho": 1.55e-9,
    "sig_allow": 350.0,          # 굽힘+축 극한 허용 (프로젝트 기준)
    "sig_typ": 750.0,            # 참고: Easy Composites 롤랩 T700 0/90 길이방향 인장 750 MPa, 압축 600 MPa, E 90 GPa
    "tau_allow": 60.0,           # 비틀림 전단 허용 (0/90 롤랩 면내 전단 강도 약 60~90 MPa 의 하한 쪽, 추정)
    "bearing_allow": 250.0,      # 얇은 벽(1 mm) 구멍 지압 허용 (추정, 준등방 CFRP 지압 400~600 MPa 의 약 1/2)
    "src": ["design/airframe_design.html CF {E_tube:70000, sigTube:350}",
            "https://www.easycomposites.co.uk/63mm-roll-wrapped-carbon-fibre-tube (750 MPa / 600 MPa / 90 GPa / 면내 G 4.6 GPa)"],
}
# 면내 전단 탄성계수 G: 0/90 롤랩은 G12 ≈ 4.6 GPa (위 출처). 튜브 비틀림 강성에는 이 값을 씀 (±45 층이 있으면 더 큼 → 보수적으로 작게).

PLA = {
    # 출력 PLA (채움 100 % 영역 기준). 강성은 등방으로 보고, 강도는 층 방향별로 따로 판정한다.
    "E": 3000.0, "nu": 0.35, "rho": 1.24e-9,
    "UTS_xy": 63.0,     # CNC Kitchen: 0° (층 안) 인장 63 MPa
    "UTS_45": 40.0,     # 45° 40 MPa
    "UTS_z": 31.0,      # 90° (층 사이) 31 MPa
    # 설계 허용 (극한 하중에 대해): 층 안 25 MPa, 층 사이 인장 12 MPa, 층 사이 전단 10 MPa.
    #  = UTS × 약 0.4 (출력 편차·노치·온도 40 °C 근처 강도 저하·크리프를 한꺼번에 덮는 계수, 추정)
    "allow_xy": 25.0, "allow_z": 12.0, "allow_shear_z": 10.0,
    "bearing_allow": 15.0,   # 프로젝트 기준 (computeDesign CF.pPrint)
    "sustained_frac": 0.3,   # 오래 걸리는 하중(예압) 은 UTS 의 30 % 이하 (크리프, 추정)
    "src": ["https://cnckitchen.com/blog/stop-printing-flat-the-45-secret-for-stronger-parts (0° 63 / 45° 40 / 90° 31 MPa)",
            "design/research/assembly/ASSEMBLY_RESEARCH.md 4절 (Ezeh & Susmel 피로 한계 약 10 % 인용)"],
}

INSERT_M3 = {
    # CNC Kitchen 'cheap vs expensive' : Ruthex M3 181 kg (1776 N), eBay 157 kg (1540 N), 사출용 39 kg (383 N), 직접 나사 142 kg.
    #   비틀림 한계 3~4 Nm (나사 머리가 먼저 끊김). 시험편은 채움·벽이 충분한 PLA 블록.
    "pull_test_N": 1540.0,          # 3D 프린트용 (eBay 급) 평균
    "pull_design_N": 1540.0 / 3.0,  # 설계 허용 = 시험 평균 / 3 (보스 100 %지만 실제 보스 벽·층 방향·반복 하중, 추정) ≈ 513 N
    "pull_project_N": 150.0,        # computeDesign CF.insertPull (프로젝트의 아주 보수적 값)
    "src": ["https://www.cnckitchen.com/blog/threaded-inserts-for-3d-prints-cheap-vs-expensive"],
}

SCREW_M3 = {
    "As": 5.03,                 # 응력 단면적 mm²
    "proof_8_8_N": 5.03 * 580,  # 8.8 급 보증하중 약 2900 N
    "preload_0p3Nm_N": 500.0,   # T = K·F·d, K 0.2 → 0.3 Nm ≈ 500 N (ASSEMBLY_RESEARCH 4)
    "preload_after_creep_N": 300.0,
}

FRICTION = {"carbon_PLA": 0.2, "src": "보수 값 (ASSEMBLY_RESEARCH 2절: μ 0.2~0.3)"}

G_MM = 9810.0  # mm/s²
