"""현재 케이스의 윗판, 몸통 내부, 보강살 평면 미리보기를 만든다.
실행: python -X utf8 make_preview.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle

import make_kindeck_case as g


plt.rcParams["font.family"] = "Malgun Gothic"
INK = "#30343a"
MID = "#7a838d"
PALE = "#e7eaee"
GREEN = "#dff3ea"


def outline(ax, length):
    ax.add_patch(FancyBboxPatch((0, 0), g.W, length,
                                boxstyle=f"round,pad=0,rounding_size={g.R_CORNER}",
                                facecolor=PALE, edgecolor=INK, linewidth=1.8))
    ax.set_xlim(-7, g.W + 7)
    ax.set_ylim(-10, length + 10)
    ax.set_aspect("equal")
    ax.axis("off")


def screws(ax, plate=True):
    for u, s in g.SCREWS:
        y = s if plate else s * g.COS
        ax.add_patch(Circle((u, y), g.CSK_D / 2 if plate else g.BOSS_HALF,
                            facecolor="white", edgecolor=MID, linewidth=1.2))
        ax.add_patch(Circle((u, y), g.SCREW_CLEAR / 2 if plate else g.SCREW_PILOT / 2,
                            facecolor=PALE, edgecolor=INK, linewidth=1))


def buttons(ax, numbered=False):
    for i, (u, s) in enumerate(g.BUTTONS):
        ax.add_patch(Circle((u, s), g.BTN_HOLE / 2,
                            facecolor="white", edgecolor=INK, linewidth=1.4))
        if numbered:
            row_from_front, col = divmod(i, g.COLS)
            number = (g.ROWS - 1 - row_from_front) * g.COLS + col + 1
            ax.text(u, s, str(number), ha="center", va="center", fontsize=10, color=INK)


def main():
    fig, axes = plt.subplots(1, 3, figsize=(17, 6.2), facecolor="white")
    fig.suptitle(f"Kindeck v1 케이스 · 버튼 {len(g.BUTTONS)}개 ({g.COLS}열 × {g.ROWS}행)",
                 fontsize=17, weight="bold")

    ax = axes[0]
    outline(ax, g.S_LEN)
    buttons(ax, numbered=True)
    screws(ax)
    ax.text(g.TITLE[1], g.TITLE[2], "Kindeck", ha="center", va="center", color=MID, fontsize=13)
    ax.set_title("조립 모습 · 윗판 바깥면", fontsize=13, pad=9)

    ax = axes[1]
    outline(ax, g.D)
    ax.add_patch(FancyBboxPatch((g.WALL, g.WALL), g.W - 2 * g.WALL, g.D - 2 * g.WALL,
                                boxstyle="round,pad=0,rounding_size=2", facecolor="white",
                                edgecolor=INK, linewidth=1.2))
    screws(ax, plate=False)
    board_x = g.UNO_X0
    board_y = g.UNO_YEDGE - g.UNO_L
    ax.add_patch(Rectangle((board_x, board_y), g.UNO_W, g.UNO_L,
                           facecolor=GREEN, edgecolor="#0f6e56", linewidth=1.4))
    ax.text(board_x + g.UNO_W / 2, board_y + g.UNO_L / 2,
            "우노 R3", ha="center", va="center", color="#0f6e56", fontsize=12)
    usb_x = g.UNO_X0 + g.USB_CENTER_BY - g.USB_W / 2
    ax.add_patch(Rectangle((usb_x, g.D - g.WALL - 1), g.USB_W, g.WALL + 2,
                           facecolor=MID, edgecolor=INK))
    ax.set_title("몸통 내부 · 우노 위치", fontsize=13, pad=9)

    ax = axes[2]
    outline(ax, g.S_LEN)
    for s in g.RIBS_U:
        ax.add_patch(Rectangle((12, s - g.RIB_T / 2),
                               g.BTN_U0 + g.PITCH * (g.COLS - 1) - 4, g.RIB_T,
                               facecolor=MID, edgecolor="none"))
    for u in g.RIBS_S:
        ax.add_patch(Rectangle((u - g.RIB_T / 2, 14), g.RIB_T, g.S_LEN - 28,
                               facecolor=MID, edgecolor="none"))
    buttons(ax)
    screws(ax)
    ax.set_title("윗판 밑면 · 보강살", fontsize=13, pad=9)

    fig.tight_layout(rect=(0, 0, 1, 0.92), w_pad=2)
    fig.savefig(Path(__file__).with_name("Kindeck_v1_preview.png"), dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    main()
