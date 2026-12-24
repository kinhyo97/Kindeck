"""
Kindeck v1 케이스 (3D 프린트 STL): 버튼 12개(4열 × 3행) + 아두이노 우노 R3 호환 보드.
  몸통(tub) : 바닥 + 옆벽 4개. 윗면이 20도로 기울어 있고 열려 있다. 그대로 세워서 출력.
  윗판(plate): 두께 2 평판. 버튼 구멍 12개, 'Kindeck' 각인. 바깥면을 바닥에 놓고 출력.
좌표(조립 상태): x = 왼쪽부터, y = 앞(사용자 쪽)부터 뒤로, z = 바닥부터 위로.
윗판 좌표: u = x, s = 앞 모서리부터 경사를 따라 잰 거리, n = 윗면에서 바깥으로.
숫자를 고치고 다시 실행:  python -X utf8 make_kindeck_case.py
필요: pip install manifold3d numpy matplotlib      단위 mm
"""
import math, os, struct, zipfile
import numpy as np
import manifold3d as m3d
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

OUT = os.path.dirname(os.path.abspath(__file__))
M = m3d.Manifold

# ---------------- 외형 ----------------
W = 172.0            # 폭 (x): 버튼 칸 112 + 우노 칸 60
D = 88.0             # 깊이 (y)
H0 = 32.0            # 앞쪽 높이 (30이면 우노 앞쪽 핀에 꽂은 점퍼선이 윗판에 닿음)
ANGLE = 20.0         # 윗판 경사 (도)
R_CORNER = 4.0
WALL = 2.0
FLOOR = 2.0
PLATE_T = 2.0        # 윗판 두께 = 버튼 걸쇠 틈 (실측 2)
SEG = 96
TAN, COS, SIN = (f(math.radians(ANGLE)) for f in (math.tan, math.cos, math.sin))
S_LEN = D / COS      # 윗판 경사 방향 길이
H_REAR = H0 + D * TAN

# ---------------- 버튼 (원형 스냅인, 사용자 실측 2026-12-22) ----------------
BTN_HOLE = 17.2      # 걸쇠 포함 가장 넓은 곳 17.8보다 작아야 걸린다. 보정 없이 이 값 그대로 (출력하면 약 17.0)
BTN_FLANGE = 20.0    # 테두리 지름
BTN_BODY = 17.8      # 몸통 가장 넓은 곳
BTN_DEPTH = 23.0     # 테두리 밑면 ~ 단자 끝
PITCH = 24.0
COLS, ROWS = 4, 3
BTN_U0 = 20.0                                   # 첫 열 중심
BTN_S0 = (S_LEN - PITCH * (ROWS - 1)) / 2       # 첫 행(앞줄) 중심: 위아래 가운데
BUTTONS = [(BTN_U0 + PITCH * c, BTN_S0 + PITCH * r) for r in range(ROWS) for c in range(COLS)]

# ---------------- 윗판 나사 (M3, 몸통 기둥에 손으로 탭) ----------------
SCREW_PILOT = 2.7
SCREW_DEPTH = 10.0   # 윗판 밑면부터. M3x8~10 사용
SCREW_CLEAR = 3.7
CSK_D = 6.6
SCREWS = [(u, s) for u in (5.5, BTN_U0 + PITCH * (COLS - 1) + 15.0, W - 5.5) for s in (7.0, S_LEN - 10.0)]
BOSS_HALF = 4.0      # 기둥 x 방향 반폭
BOSS_Y = 11.5        # 기둥이 벽에서 안쪽으로 나온 길이
HANG_U = 126.0       # 이보다 오른쪽(우노 칸) 기둥은 바닥까지 안 내리고 벽에 매단다 (보드와 안 닿게)

# ---------------- 윗판 밑면 보강살 ----------------
RIB_H, RIB_T = 4.0, 2.0
RIBS_U = [BTN_S0 + PITCH * (r + 0.5) for r in range(ROWS - 1)]   # 행 사이, u 방향
RIBS_S = [BTN_U0 + PITCH * (c + 0.5) for c in (0, 2)]            # 열 사이, s 방향

# ---------------- 우노 R3 (68.58 x 53.34, 정품 도면 기준. 사용자 실측 68 x 53) ----------------
UNO_L, UNO_W = 68.58, 53.34
UNO_X0 = 115.0                 # 보드 왼쪽 모서리 (x)
UNO_USB_OUT = 6.35             # USB-B 단자가 보드 끝에서 나온 길이 -> 뒷벽 바깥면과 맞춤
UNO_YEDGE = D - UNO_USB_OUT    # 보드의 USB 쪽 끝 (y)
POST_H = 5.0                   # 보드 받침 기둥 높이
POST_D = 6.0
UNO_HOLES = [(13.97, 2.54), (15.24, 50.8), (66.04, 7.62), (66.04, 35.56)]  # 보드 좌표 (USB 끝부터, 전원잭 쪽 변부터)
USB_CENTER_BY = 38.1
USB_W, USB_H = 13.0, 12.0      # 뒷벽 구멍 (단자 12 x 11 + 여유)
PCB_T = 1.6

def uno_xy(bx, by):
    return UNO_X0 + by, UNO_YEDGE - bx

# ---------------- 각인 ----------------
ENGRAVE = 0.6
F_TITLE = r"C:\Windows\Fonts\BRLNSDB.TTF"
TITLE = ("Kindeck", 142.5, 16.0, 7.0, 0.3)   # 글자, 중심 u, 밑줄 s, 대문자 높이, 자간

def glyph_cs(ch, font):
    polys = [[tuple(map(float, p)) for p in poly[:-1]]
             for poly in TextPath((0, 0), ch, size=100, prop=font).to_polygons() if len(poly) > 3]
    area = sum(x0 * y1 - x1 * y0 for p in polys for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]))
    return m3d.CrossSection([p[::-1] for p in polys] if area < 0 else polys)

def text_cs(text, cu, s_base, cap, gap, font_file=F_TITLE):
    font = FontProperties(fname=font_file)
    k = cap / glyph_cs("T", font).bounds()[3]
    out, parts = 0.0, []
    for i, ch in enumerate(text):
        adv = TextPath((0, 0), text[:i + 1] + "|", size=100, prop=font).get_extents().x1 \
            - TextPath((0, 0), "|", size=100, prop=font).get_extents().x1
        parts.append(glyph_cs(ch, font).scale((k, k)).translate((out * k + gap * i, 0)))
        out = adv
    cs = m3d.CrossSection.batch_boolean(parts, m3d.OpType.Add)
    b = cs.bounds()
    return cs.translate((cu - (b[0] + b[2]) / 2, s_base))

# ---------------- 도형 도우미 ----------------
def to_world(local):
    """윗판 좌표 (u, s, n) -> 조립 좌표."""
    return local.rotate((ANGLE, 0, 0)).translate((0, 0, H0))

def to_local(world):
    return world.translate((0, 0, -H0)).rotate((-ANGLE, 0, 0))

def rrect(w, l, r, h, z0=0.0, x0=0.0, y0=0.0):
    cs = m3d.CrossSection.square((w - 2 * r, l - 2 * r)).translate((r, r)).offset(
        r, m3d.JoinType.Round, 2.0, SEG)
    return M.extrude(cs, h).translate((x0, y0, z0))

def cyl(d, h, x, y, z):
    return M.cylinder(h, d / 2, d / 2, SEG).translate((x, y, z))

def box(x0, x1, y0, y1, z0, z1):
    return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))

def footprint(h=200.0):
    return rrect(W, D, R_CORNER, h)

def above_plate_underside():
    """윗판 밑면보다 위쪽 공간 전체."""
    return to_world(box(-50, W + 50, -50, S_LEN + 50, -PLATE_T, 200))

def boss(u, s):
    """윗판 나사 기둥. 구멍이 경사 때문에 아래로 갈수록 뒤로 가므로 y로 길게 만든다."""
    front = s < S_LEN / 2
    x0, x1 = u - BOSS_HALF, u + BOSS_HALF
    y0, y1 = (0.0, WALL + BOSS_Y) if front else (D - WALL - BOSS_Y, D)
    if u < HANG_U:
        return box(x0, x1, y0, y1, 0, 200)
    # 매단 기둥: 밑을 45도로 깎아 서포트 없이 출력
    y_mid = s * COS
    zb = H0 + y_mid * TAN - (PLATE_T + SCREW_DEPTH + 2.5) * COS - 2.0
    yw, yi = (y0, y1) if front else (y1, y0)          # 벽 쪽, 안쪽
    drop = abs(yi - yw)
    pts = [(x, y, z) for x in (x0, x1) for (y, z) in ((yw, zb - drop), (yi, zb), (yi, 200), (yw, 200))]
    return M.hull_points(pts)

def screw_local(d, n0, n1, u, s):
    return cyl(d, n1 - n0, u, s, n0)

def build_tub_solid():
    """구멍을 뚫기 전 몸통."""
    tub = footprint() - rrect(W - 2 * WALL, D - 2 * WALL, R_CORNER - WALL, 300,
                              z0=FLOOR, x0=WALL, y0=WALL)
    for u, s in SCREWS:
        tub = tub + (boss(u, s) ^ footprint())
    for bx, by in UNO_HOLES:
        x, y = uno_xy(bx, by)
        tub = tub + cyl(POST_D, POST_H + 0.01, x, y, FLOOR - 0.01)
    return tub - above_plate_underside()

def build_tub():
    tub = build_tub_solid()
    for u, s in SCREWS:
        tub = tub - to_world(screw_local(SCREW_PILOT, -PLATE_T - SCREW_DEPTH, 1, u, s))
    for bx, by in UNO_HOLES:
        x, y = uno_xy(bx, by)
        tub = tub - cyl(SCREW_PILOT, FLOOR + POST_H + 2, x, y, -1)
    xc, _ = uno_xy(0, USB_CENTER_BY)
    zc = FLOOR + POST_H + PCB_T + 5.5
    tub = tub - box(xc - USB_W / 2, xc + USB_W / 2, D - WALL - 1, D + 1, zc - USB_H / 2, zc + USB_H / 2)
    return tub

def build_plate_local():
    """윗판 (윗판 좌표: 바깥면 n = 0, 밑면 n = -PLATE_T)."""
    plate = to_local(to_world(box(-50, W + 50, -50, S_LEN + 50, -PLATE_T, 0)) ^ footprint())
    ribs = [box(12, BTN_U0 + PITCH * (COLS - 1) + 8, s - RIB_T / 2, s + RIB_T / 2, -PLATE_T - RIB_H, -PLATE_T + 0.01) for s in RIBS_U]
    ribs += [box(u - RIB_T / 2, u + RIB_T / 2, 14, S_LEN - 14, -PLATE_T - RIB_H, -PLATE_T + 0.01) for u in RIBS_S]
    for r in ribs:
        plate = plate + r
    for u, s in BUTTONS:
        plate = plate - cyl(BTN_HOLE, PLATE_T + RIB_H + 2, u, s, -PLATE_T - RIB_H - 1)
    csk = (CSK_D - SCREW_CLEAR) / 2
    for u, s in SCREWS:
        plate = plate - screw_local(SCREW_CLEAR, -PLATE_T - 1, 1, u, s)
        plate = plate - M.cylinder(csk + 0.01, SCREW_CLEAR / 2, CSK_D / 2, SEG).translate((u, s, -csk))
    plate = plate - text_cs(*TITLE).extrude(ENGRAVE + 1).translate((0, 0, -ENGRAVE))
    return plate

def write_stl(man, path):
    mesh = man.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    t = np.asarray(mesh.tri_verts)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3),
                                  ("c", "<f4", 3), ("attr", "<u2")])
    rec["n"], rec["a"], rec["b"], rec["c"] = n, a, b, c
    with open(path, "wb") as f:
        f.write(b"Kindeck v1 case".ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        f.write(rec.tobytes())
    return len(t)

if __name__ == "__main__":
    tub, plate = build_tub(), build_plate_local()
    for name, man in (("tub", tub), ("plate", plate)):
        print(f"{name}: volume {man.volume() / 1000:.1f} cm3, genus {man.genus()}, status {man.status()}")
    # 출력 방향: 몸통은 그대로, 윗판은 바깥면이 바닥
    plate_print = plate.rotate((180, 0, 0)).translate((0, S_LEN, 0))
    print_files = [os.path.join(OUT, f"Kindeck_v1_{name}.stl") for name in ("tub", "plate")]
    write_stl(tub, print_files[0])
    write_stl(plate_print, print_files[1])
    write_stl(tub + to_world(plate), os.path.join(OUT, "Kindeck_v1_assembled_preview.stl"))
    with zipfile.ZipFile(os.path.join(OUT, "Kindeck_v1_출력용.zip"), "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in print_files:
            archive.write(path, os.path.basename(path))
    print(f"size {W} x {D}, front {H0}, rear {H_REAR:.1f}, plate {W} x {S_LEN:.1f}")
    print("button rows s:", [round(BTN_S0 + PITCH * r, 1) for r in range(ROWS)])
