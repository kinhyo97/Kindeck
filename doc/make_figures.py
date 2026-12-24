"""Kindeck 문서 그림: 12버튼(4×3) 구성도·배선도·케이스 치수도면.
실행: python -X utf8 make_figures.py   (치수는 ..\case\make_kindeck_case.py에서 읽는다)"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle, Polygon
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "case"))
import make_kindeck_case as g
plt.rcParams["font.family"] = "Malgun Gothic"
INK, SUB, LINE = "#222222", "#555555", "#888888"
C1, C2, C3 = "#E1F5EE", "#EEEDFE", "#EFEFEF"

# 문서의 12개 버튼: 뒤(위)줄 1~4, 가운데 5~8, 앞줄 9~12
COLS, ROWS = 4, 3
PINS = [f"D{i}" for i in range(2, 13)] + ["A0"]
def btn_no(col, row_from_front):
    return (g.ROWS - 1 - row_from_front) * g.COLS + col + 1

def rbox(ax, x, y, w, h, title, sub="", fc=C3):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2", fc=fc, ec=LINE, lw=1))
    ax.text(x + w / 2, y + h / 2 + (1.6 if sub else 0), title, ha="center", va="center", fontsize=13, color=INK, weight="bold")
    if sub:
        ax.text(x + w / 2, y + h / 2 - 2.2, sub, ha="center", va="center", fontsize=10.5, color=SUB)

def arrow(ax, p, q, both=False):
    ax.annotate("", xy=q, xytext=p, arrowprops=dict(arrowstyle="<|-|>" if both else "-|>", color=INK, lw=1.3))

# ---------------- 구성도 ----------------
fig, ax = plt.subplots(figsize=(11, 6.2)); ax.set_xlim(0, 110); ax.set_ylim(0, 62); ax.axis("off")
for x, t in ((3, "Kindeck 본체 (3D 프린트 케이스)"), (59, "윈도우 PC")):
    ax.add_patch(FancyBboxPatch((x, 3), 48, 54, boxstyle="round,pad=0,rounding_size=2", fc="none", ec=LINE, lw=1, ls="--"))
    ax.text(x + 2.5, 53, t, fontsize=13, color=INK, weight="bold")
rbox(ax, 8, 36, 38, 11, "버튼 12개 (4 × 3)", "4열 × 3행 스냅인 버튼")
rbox(ax, 8, 12, 38, 11, "아두이노 우노 R3 (CH340)", "누름 감지, 짧게/길게 구분", C1)
rbox(ax, 64, 40, 38, 9, "설정 파일", "버튼별 이름, 명령, 폴더")
rbox(ax, 64, 24, 38, 9, "Kindeck 프로그램 (Python)", "시리얼 수신, 명령 실행", C2)
rbox(ax, 64, 8, 38, 9, "실행되는 것", "git, docker, 앱, 사이트")
arrow(ax, (27, 36), (27, 23.3))
ax.text(28.5, 29.5, "D2~D12, A0 + GND", fontsize=10.5, color=SUB, va="center")
arrow(ax, (46.3, 17.5), (63.7, 27.5))
ax.text(55, 31.5, "USB-B\n시리얼", fontsize=10.5, color=SUB, ha="center", va="center")
arrow(ax, (83, 39.7), (83, 33.3), both=True); arrow(ax, (83, 23.7), (83, 17.3))
ax.text(55, 60, "Kindeck 12버튼 구성도", fontsize=16, ha="center", weight="bold", color=INK)
fig.savefig(os.path.join(HERE, "구성도.png"), dpi=130, bbox_inches="tight"); plt.close(fig)

# ---------------- 배선도 ----------------
fig, ax = plt.subplots(figsize=(12, 7)); ax.set_xlim(0, 120); ax.set_ylim(0, 70); ax.axis("off")
ax.text(60, 67.5, "Kindeck 12버튼 배선도 (케이스 앞에서 윗판을 본 방향)", fontsize=16, ha="center", weight="bold", color=INK)
bx, by, dx, dy = 12, 50, 16, 15
pos = {}
for r in range(ROWS):            # r = 0 이 뒤(위)줄
    for c in range(COLS):
        n = r * COLS + c + 1
        x, y = bx + dx * c, by - dy * r
        pos[n] = (x, y)
        ax.add_patch(Circle((x, y), 4.6, fc=C3, ec=INK, lw=1.2))
        ax.text(x, y + 1.0, str(n), ha="center", va="center", fontsize=14, weight="bold", color=INK)
        ax.text(x, y - 2.0, PINS[n - 1], ha="center", va="center", fontsize=10.5, color="#0F6E56")
    y = by - dy * r - 6.3      # GND 공통선
    ax.plot([bx - 2, bx + dx * (COLS - 1) + 2], [y, y], color=INK, lw=1.6)
    for c in range(COLS):
        ax.plot([bx + dx * c + 1.5] * 2, [y, y + 2.0], color=INK, lw=1.6)
xg = bx + dx * (COLS - 1) + 6
ax.plot([bx + dx * (COLS - 1) + 2, xg, xg], [by - 6.3, by - 6.3, by - dy * (ROWS - 1) - 6.3], color=INK, lw=1.6)
for r in range(1, ROWS):
    ax.plot([bx + dx * (COLS - 1) + 2, xg], [by - dy * r - 6.3] * 2, color=INK, lw=1.6)
ax.text(bx - 3, 6.5, "뒤(위)줄 = 1~4, 가운데 = 5~8, 앞줄 = 9~12.  굵은 선 = GND 공통선 (버튼마다 단자 하나씩 전부 이음)", fontsize=10.5, color=SUB)
# 우노
ux, uy, uw, uh = 84, 14, 30, 44
ax.add_patch(FancyBboxPatch((ux, uy), uw, uh, boxstyle="round,pad=0,rounding_size=1", fc=C1, ec=INK, lw=1.2))
ax.text(ux + 8, uy + uh - 7, "우노 R3", ha="center", fontsize=14, weight="bold", color=INK)
ax.add_patch(Rectangle((ux + 18, uy + uh - 1), 9, 5, fc="#BBBBBB", ec=INK)); ax.text(ux + 22.5, uy + uh + 5, "USB-B (뒤쪽)", ha="center", fontsize=10, color=SUB)
dig = ["D13", "D12", "D11", "D10", "D9", "D8", "D7", "D6", "D5", "D4", "D3", "D2", "D1", "D0"]
for i, p in enumerate(dig):
    y = uy + uh - 5 - i * 2.75
    used = p in PINS
    ax.add_patch(Rectangle((ux + uw - 2.2, y - 0.9), 1.8, 1.8, fc=INK if used else "white", ec=INK))
    ax.text(ux + uw - 3, y, p + (f"  ← {PINS.index(p) + 1}번" if used else ""), ha="right", va="center", fontsize=9.5, color=INK if used else LINE)
ana = ["GND", "GND", "A0", "A1", "A2", "A3", "A4", "A5"]
for i, p in enumerate(ana):
    y = uy + 22 - i * 2.75
    used = p in PINS or (p == "GND" and i == 0)
    ax.add_patch(Rectangle((ux + 0.4, y - 0.9), 1.8, 1.8, fc=INK if used else "white", ec=INK))
    lab = p + (f"  ← {PINS.index(p) + 1}번" if p in PINS else ("  ← 공통선" if used else ("  (v2 화면용)" if p in ("A4", "A5") else "")))
    ax.text(ux + 3, y, lab, ha="left", va="center", fontsize=9.5, color=INK if used else LINE)
ax.annotate("", xy=(ux + 0.2, uy + 22), xytext=(xg, by - dy - 6.3), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.6))
ax.text((xg + ux) / 2, 36.5, "GND 1가닥", fontsize=10.5, color=SUB, ha="center")
ax.text(ux + uw / 2, 9.5, "D0, D1(시리얼), D13(LED)은 쓰지 않는다", fontsize=10, color=SUB, ha="center")
fig.savefig(os.path.join(HERE, "배선도.png"), dpi=130, bbox_inches="tight"); plt.close(fig)

# ---------------- 치수도면 ----------------
fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 6.6), gridspec_kw=dict(width_ratios=[2.1, 1]))
a1.set_title(f"윗판 (바깥면, 앞이 아래)  {g.W:.0f} x {g.S_LEN:.1f}, 두께 {g.PLATE_T:.0f}", fontsize=13)
a1.add_patch(FancyBboxPatch((0, 0), g.W, g.S_LEN, boxstyle=f"round,pad=0,rounding_size={g.R_CORNER}", fc="white", ec=INK, lw=1.4))
for i, (u, s) in enumerate(g.BUTTONS):
    a1.add_patch(Circle((u, s), g.BTN_FLANGE / 2, fc="none", ec=LINE, lw=0.8, ls="--"))
    a1.add_patch(Circle((u, s), g.BTN_HOLE / 2, fc=C3, ec=INK, lw=1.1))
    a1.text(u, s, str(btn_no(i % g.COLS, i // g.COLS)), ha="center", va="center", fontsize=11, color=INK)
for u, s in g.SCREWS:
    a1.add_patch(Circle((u, s), g.SCREW_CLEAR / 2, fc="white", ec=INK, lw=1)); a1.add_patch(Circle((u, s), g.CSK_D / 2, fc="none", ec=LINE, lw=0.7))
a1.text(g.TITLE[1], g.TITLE[2] + 2.5, "Kindeck (각인)", ha="center", va="center", fontsize=12, style="italic", color=SUB)
a1.text(g.TITLE[1], 55, "우노 칸\n(v2에서 화면 자리)", ha="center", va="center", fontsize=11, color=LINE)
for c in range(g.COLS):
    u = g.BTN_U0 + g.PITCH * c
    a1.plot([u, u], [-3, -9], color=LINE, lw=0.7); a1.text(u, -13, f"{u:.0f}", ha="center", fontsize=10, color=INK)
for r in range(g.ROWS):
    s = g.BTN_S0 + g.PITCH * r
    a1.plot([-3, -9], [s, s], color=LINE, lw=0.7); a1.text(-11, s, f"{s:.1f}", ha="right", va="center", fontsize=10, color=INK)
a1.text(g.W / 2, -21, f"x (왼쪽 끝부터).  버튼 구멍 {g.BTN_HOLE} x {len(g.BUTTONS)}, 간격 {g.PITCH:.0f}.  나사 구멍 {g.SCREW_CLEAR} + 접시 {g.CSK_D} x {len(g.SCREWS)}", ha="center", fontsize=10.5, color=SUB)
a1.text(-27, g.S_LEN / 2, "앞 모서리부터 경사를 따라", rotation=90, va="center", fontsize=10.5, color=SUB)
a1.set_xlim(-32, g.W + 6); a1.set_ylim(-26, g.S_LEN + 6); a1.set_aspect("equal"); a1.axis("off")

a2.set_title("옆모습 (왼쪽이 앞)", fontsize=13)
a2.add_patch(Polygon([(0, 0), (g.D, 0), (g.D, g.H_REAR), (0, g.H0)], closed=True, fc=C3, ec=INK, lw=1.4))
zc = g.FLOOR + g.POST_H + g.PCB_T
a2.add_patch(Rectangle((g.UNO_YEDGE - g.UNO_L, g.FLOOR + g.POST_H), g.UNO_L, g.PCB_T, fc="#0F6E56", ec="none"))
a2.add_patch(Rectangle((g.D - 16, zc), 16, 11, fc="#BBBBBB", ec=INK, lw=0.8))
a2.text(g.D - 30, zc + 4, "우노", fontsize=10, color=INK, ha="right"); a2.text(g.D + 2, zc + 5, "USB", fontsize=10, color=INK, va="center")
for r in range(g.ROWS):
    s = g.BTN_S0 + g.PITCH * r
    y0, z0 = s * g.COS, g.H0 + s * g.SIN
    a2.plot([y0, y0 + g.BTN_DEPTH * g.SIN], [z0, z0 - g.BTN_DEPTH * g.COS], color=INK, lw=5, alpha=0.35, solid_capstyle="butt")
a2.text(30, 20, "버튼 (깊이 23)", fontsize=10, color=SUB)
a2.annotate("", xy=(0, -5), xytext=(g.D, -5), arrowprops=dict(arrowstyle="<|-|>", color=INK, lw=1)); a2.text(g.D / 2, -10, f"{g.D:.0f}", ha="center", fontsize=11)
a2.annotate("", xy=(-5, 0), xytext=(-5, g.H0), arrowprops=dict(arrowstyle="<|-|>", color=INK, lw=1)); a2.text(-7, g.H0 / 2, f"{g.H0:.0f}", ha="right", va="center", fontsize=11)
a2.annotate("", xy=(g.D + 12, 0), xytext=(g.D + 12, g.H_REAR), arrowprops=dict(arrowstyle="<|-|>", color=INK, lw=1)); a2.text(g.D + 14, g.H_REAR / 2 + 12, f"{g.H_REAR:.0f}", va="center", fontsize=11)
a2.text(20, g.H0 + 20 * g.TAN + 5, f"경사 {g.ANGLE:.0f}도", fontsize=11, color=INK, rotation=g.ANGLE)
a2.set_xlim(-18, g.D + 24); a2.set_ylim(-14, g.H_REAR + 8); a2.set_aspect("equal"); a2.axis("off")
fig.suptitle(f"Kindeck v1 치수도면  (전체 {g.W:.0f} x {g.D:.0f} x {g.H_REAR:.0f}, 단위 mm)", fontsize=16, weight="bold")
fig.savefig(os.path.join(HERE, "..", "case", "Kindeck_v1_치수도면.png"), dpi=120, bbox_inches="tight"); plt.close(fig)
print("ok")
