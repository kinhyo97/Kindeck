"""Kindeck v1 검사: 윗판 맞물림, 부품 간섭, 나사 구멍, STL 상태.
실행: python -X utf8 check_kindeck_case.py   (먼저 make_kindeck_case.py 실행)
부품은 단순한 원통/상자로 근사한다. 단위 mm."""
import collections, os, struct, sys
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_kindeck_case as g
M = g.M

tub, solid = g.build_tub(), g.build_tub_solid()
plate = g.to_world(g.build_plate_local())
case = tub + plate
print(f"윗판 x 몸통 겹침 {(tub ^ plate).volume():.3f} mm3 (0이어야 함)")

# ---- 버튼: 몸통(지름 17.8, 단자 끝까지 23) + 납땜/전선 여유(지름 8, 8 더) ----
WIRE = 8.0
btn = {}
for i, (u, s) in enumerate(g.BUTTONS):
    body = g.cyl(g.BTN_BODY, g.BTN_DEPTH - g.PLATE_T - 0.2, u, s, -g.BTN_DEPTH)      # 윗판 밑면 0.2 아래부터
    wire = g.cyl(8.0, WIRE, u, s, -g.BTN_DEPTH - WIRE)
    flange = g.cyl(g.BTN_FLANGE, 1.5, u, s, 0.05)
    btn[f"버튼{i + 1}"] = g.to_world(body + wire + flange)

# ---- 우노: 기판, USB-B, 전원잭, 핀헤더, 꽂힌 점퍼선(헤더 위 14 + 꺾임 3) ----
zp = g.FLOOR + g.POST_H            # 기판 밑면
zt = zp + g.PCB_T                  # 기판 윗면
def ub(bx0, bx1, by0, by1, z0, z1):
    (x0, y0), (x1, y1) = g.uno_xy(bx1, by0), g.uno_xy(bx0, by1)
    return g.box(x0, x1, y0, y1, z0, z1)
uno = {
    "우노 기판": ub(0, g.UNO_L, 0, g.UNO_W, zp, zt),
    "USB-B 단자": ub(-g.UNO_USB_OUT + g.WALL + 0.3, 10, 32.1, 44.1, zt, zt + 11),
    "전원잭": ub(-1.8, 11.5, 3.1, 12.1, zt, zt + 11),
    "디지털 헤더+점퍼": ub(18.0, 65.0, 49.5, 52.1, zt, zt + 8.5 + 14 + 3),
    "전원/아날로그 헤더+점퍼": ub(27.0, 65.0, 1.3, 3.9, zt, zt + 8.5 + 14 + 3),
}
parts = {**btn, **uno}
bad = 0
for n, p in parts.items():
    ov = (p ^ case).volume()
    if n in btn:  # 테두리는 윗판 위, 몸통은 구멍 안이라 케이스와 겹치면 안 됨
        gap_floor = p.min_gap(g.box(0, g.W, 0, g.D, 0, g.FLOOR), 60)
        if ov > 0.01 or gap_floor < 2:
            bad += 1; print(f"  문제 {n}: 케이스 겹침 {ov:.2f} mm3, 바닥까지 {gap_floor:.1f}")
    else:
        print(f"{n}: 케이스 겹침 {ov:.2f} mm3, 윗판까지 {p.min_gap(plate, 60):.1f}")
print(f"버튼 {len(g.BUTTONS)}개: 케이스와 겹치거나 바닥 여유 2 미만인 것 {bad}개")
gb = min(a.min_gap(b, 60) for a in btn.values() for b in uno.values())
print(f"버튼(전선 여유 포함) - 우노 최소 간격 {gb:.1f}")
names = list(btn)
gbb = min(btn[a].min_gap(btn[b], 30) for i, a in enumerate(names) for b in names[i + 1:])
print(f"버튼 테두리끼리 최소 간격 {gbb:.1f}")
lo = min(p.bounding_box()[2] for p in btn.values())
print(f"버튼 전선 여유의 가장 낮은 점 z = {lo:.1f} (바닥 윗면 {g.FLOOR})")

# ---- 나사: 탭 구멍이 플라스틱 안에 다 들어 있는지 ----
for u, s in g.SCREWS:
    hole = g.to_world(g.screw_local(g.SCREW_PILOT + 2.4, -g.PLATE_T - g.SCREW_DEPTH, -g.PLATE_T - 0.05, u, s))
    print(f"나사 ({u}, {s:.1f}): 구멍 둘레 살 1.2 기준 채움 {(hole ^ solid).volume() / hole.volume() * 100:.1f}% (100이어야 함)")
for bx, by in g.UNO_HOLES:
    x, y = g.uno_xy(bx, by)
    print(f"우노 기둥 ({bx}, {by}) -> x {x:.1f}, y {y:.1f}, 벽/기둥과 겹침 없이 서 있는지: "
          f"{(g.cyl(g.POST_D, g.POST_H, x, y, g.FLOOR) ^ solid).volume() / (np.pi * 9 * g.POST_H) * 100:.0f}%")

# ---- 구멍 목록 (윗판) ----
def holes(man):
    out = []
    for p in man.slice(-1.0).to_polygons():
        p = np.array(p)
        if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) < 0:
            c = (p.max(0) + p.min(0)) / 2
            out.append((round(float(np.ptp(p[:, 0])), 1), round(float(c[0]), 1), round(float(c[1]), 1)))
    return out
hs = holes(g.build_plate_local())
print("윗판 구멍 지름별 개수:", dict(collections.Counter(h[0] for h in hs)))

for f in ("tub", "plate"):
    d = open(os.path.join(HERE, f"Kindeck_v1_{f}.stl"), "rb").read()
    n = struct.unpack("<I", d[80:84])[0]
    a = np.frombuffer(d[84:84 + n * 50], dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])["v"]
    e = collections.Counter()
    for t in a:
        q = [p.tobytes() for p in t]
        for i in range(3):
            e[(q[i], q[(i + 1) % 3])] += 1
    open_edges = sum(1 for (p, q), c in e.items() if e.get((q, p), 0) != c)
    v = a.reshape(-1, 3)
    print(f"STL {f}: 크기 {(v.max(0) - v.min(0)).round(2)}, 최저 z {v[:, 2].min():.2f}, 열린 모서리 {open_edges} (0이어야 함)")
