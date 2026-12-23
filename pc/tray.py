"""
Kindeck 트레이 프로그램: 백그라운드에서 돌고, 창에서 버튼마다 등록된 명령을 보여 준다.
실행 (윈도우): .venv\\Scripts\\pythonw pc/tray.py          창을 띄우며 켜짐
               .venv\\Scripts\\pythonw pc/tray.py --hidden 트레이에만 (윈도우 시작 시 실행용)
이미 켜져 있을 때 다시 실행하면 켜져 있는 쪽의 창이 앞으로 나온다.
창에서 버튼 칸을 클릭하면 실제 버튼을 누른 것처럼 명령이 실행된다.
끝내기: 트레이 아이콘 우클릭 -> 종료. 창의 X는 창만 닫는다.
창 위쪽 막대를 끌면 창이 움직이고, 핀 버튼은 다른 창 위에 항상 보이게 고정한다.

아이콘 색: 초록 = 우노 연결됨, 회색 = 우노 찾는 중, 빨강 = 설정 파일 오류
기록은 pc/kindeck.log에 남는다.
"""
import json
import logging
import os
import queue
import socket
import subprocess
import sys
import threading
import time
import tkinter as tk
from logging.handlers import RotatingFileHandler
from pathlib import Path

import pystray
from PIL import Image, ImageDraw

import kindeck

HERE = Path(__file__).resolve().parent
LOG_FILE = HERE / "kindeck.log"
APP = "Kindeck"
ROWS, COLS = 3, 5                 # 버튼 번호: 뒷줄 왼쪽부터 1~5, 가운데 6~10, 앞줄 11~15
INSTANCE_PORT = 47815             # 한 번만 실행 + "창 띄워" 신호용 (127.0.0.1에서만)
COLORS = {"connected": "#1D9E75", "searching": "#8A8A8A", "error": "#D0453A"}
FONT = "Malgun Gothic" if kindeck.SYSTEM == "windows" else ""

log = kindeck.log


def make_icon(color):
    """둥근 사각형 위에 버튼 15개(3줄 x 5칸)를 그린 64px 아이콘."""
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((2, 12, 61, 51), radius=8, fill=color)
    for row in range(ROWS):
        for col in range(COLS):
            x, y = 11 + col * 10.5, 21 + row * 10.5
            d.ellipse((x - 3.5, y - 3.5, x + 3.5, y + 3.5), fill="white")
    return img


ICONS = {state: make_icon(color) for state, color in COLORS.items()}


def open_path(path):
    if kindeck.SYSTEM == "windows":
        os.startfile(path)
    else:
        subprocess.Popen(["xdg-open", str(path)])


# ---------------- 윈도우 시작 시 실행 (HKCU\...\Run 레지스트리) ----------------
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def autostart_command():
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    return f'"{pythonw}" "{Path(__file__).resolve()}" --hidden'


def autostart_enabled():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            return winreg.QueryValueEx(key, APP)[0] == autostart_command()
    except OSError:
        return False


def set_autostart(on):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if on:
            winreg.SetValueEx(key, APP, 0, winreg.REG_SZ, autostart_command())
        else:
            try:
                winreg.DeleteValue(key, APP)
            except FileNotFoundError:
                pass


# ---------------- 한 번만 실행 ----------------
def claim_instance():
    """처음 켜진 거면 신호를 받을 소켓을 돌려준다. 이미 켜져 있으면 그쪽에 창을 띄우라고 알리고 None.
    두 개가 켜지면 둘째가 포트를 못 열고 계속 재시도하게 되므로 막는다."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        server.bind(("127.0.0.1", INSTANCE_PORT))
        server.listen()
        return server
    except OSError:
        server.close()
    try:
        with socket.create_connection(("127.0.0.1", INSTANCE_PORT), timeout=2) as c:
            c.sendall(b"show")
    except OSError as e:
        log.warning(f"이미 켜진 Kindeck에 알리지 못함: {e}")
    return None


# ---------------- 화면 색과 글꼴 ----------------
THEME = dict(
    bg="#16171A", border="#2B2D33", bar="#1D1F23", text="#ECEDEF", sub="#8B8F98", dim="#4A4D55",
    cell="#24262B", cell_hover="#2E3137", cell_empty="#1B1C20", accent="#1D9E75", flash="#23C28F",
    danger="#C4413A",
)
# 윈도우 기본 아이콘 글꼴 (Segoe Fluent Icons는 11, MDL2 Assets는 10에 있음). 없으면 글자로 대신.
# 창을 만든 뒤 pick_icon_font()가 정한다.
ICON_FONT = ""
GLYPH = {"pin": "\uE718", "pinned": "\uE840", "settings": "\uE713", "min": "\uE921", "close": "\uE8BB"}
TEXT_GLYPH = {"pin": "핀", "pinned": "핀", "settings": "설정", "min": "_", "close": "X"}
UI_STATE = HERE / "ui_state.json"   # 화면 고정, 창 위치 기억


def load_ui_state():
    try:
        return json.loads(UI_STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_ui_state(state):
    try:
        UI_STATE.write_text(json.dumps(state), encoding="utf-8")
    except OSError as e:
        log.warning(f"창 상태 저장 실패: {e}")


def pick_icon_font():
    global ICON_FONT
    import tkinter.font
    families = set(tkinter.font.families())
    ICON_FONT = next((f for f in ("Segoe Fluent Icons", "Segoe MDL2 Assets") if f in families), "")


def rounded_rect(canvas, x0, y0, x1, y1, r, **kw):
    pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1,
           x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
    return canvas.create_polygon(pts, smooth=True, **kw)


# ---------------- 제목 표시줄 버튼 ----------------
class BarButton(tk.Label):
    def __init__(self, parent, glyph, command, hover=THEME["cell_hover"], tip=""):
        super().__init__(parent, width=3, bg=THEME["bar"], fg=THEME["sub"], cursor="hand2",
                         font=(ICON_FONT, 8) if ICON_FONT else (FONT, 8))
        self.hover, self.active = hover, False
        self.set_glyph(glyph)
        self.bind("<Button-1>", lambda e: command())
        self.bind("<Enter>", lambda e: self.config(bg=self.hover, fg=THEME["text"]))
        self.bind("<Leave>", lambda e: self.config(bg=THEME["bar"], fg=self.idle_fg()))

    def set_glyph(self, glyph):
        self.config(text=GLYPH[glyph] if ICON_FONT else TEXT_GLYPH[glyph])

    def idle_fg(self):
        return THEME["accent"] if self.active else THEME["sub"]

    def set_active(self, on):
        self.active = on
        self.config(fg=self.idle_fg())


# ---------------- 버튼 한 칸 ----------------
class Cell(tk.Canvas):
    """버튼 한 칸. 칸이 작아서 명령은 마우스를 올렸을 때 on_hover(명령)로 알려 위쪽 막대에 보인다."""
    W, H, R = 72, 50, 8

    def __init__(self, parent, number, on_click, on_hover):
        super().__init__(parent, width=self.W, height=self.H, bg=THEME["bg"], highlightthickness=0, bd=0)
        self.box = rounded_rect(self, 1, 1, self.W - 1, self.H - 1, self.R, fill=THEME["cell"], outline="")
        self.num = self.create_text(6, 4, text=str(number), anchor="nw", font=(FONT, 7), fill=THEME["sub"])
        self.name = self.create_text(self.W / 2, 29, font=(FONT, 9, "bold"), width=self.W - 8, justify="center")
        self.bg = THEME["cell"]
        self.registered = False
        self.hint = ""
        self.bind("<Button-1>", lambda e: self.registered and on_click(str(number)))
        self.bind("<Enter>", lambda e: self.registered and (self.paint(THEME["cell_hover"]), on_hover(self.hint)))
        self.bind("<Leave>", lambda e: (self.paint(self.bg), on_hover(None)))

    def show(self, button):
        self.registered = bool(button)
        if button:
            command = kindeck.for_system(button.get("command")) or f"({kindeck.SYSTEM}용 명령 없음)"
            folder = kindeck.for_system(button.get("folder"))
            self.hint = command + (f"  @ {folder}" if folder else "")
            self.itemconfig(self.name, text=button.get("name", ""), fill=THEME["text"], font=(FONT, 9, "bold"))
            self.bg = THEME["cell"]
        else:
            self.hint = ""
            self.itemconfig(self.name, text="비어 있음", fill=THEME["dim"], font=(FONT, 8))
            self.bg = THEME["cell_empty"]
        self.itemconfig(self.num, fill=THEME["sub"] if button else THEME["dim"])
        self.config(cursor="hand2" if self.registered else "")
        self.paint(self.bg)

    def paint(self, color):
        self.itemconfig(self.box, fill=color)

    def flash(self):
        self.paint(THEME["flash"])
        self.after(350, lambda: self.paint(self.bg))


# ---------------- 프로그램 ----------------
class App:
    def __init__(self, server):
        self.server = server
        self.events = queue.Queue()     # 다른 스레드 -> tkinter 스레드
        self.config_mtime = None
        self.status = "우노 찾는 중"
        self.ui = load_ui_state()
        self.pinned = bool(self.ui.get("pinned"))

        self.root = tk.Tk()
        pick_icon_font()
        self.root.title(APP)
        self.root.overrideredirect(True)    # 윈도우 제목 표시줄 없이 직접 그린다
        self.root.config(bg=THEME["border"])
        self._icon_photo = tk.PhotoImage(data=self._png(ICONS["connected"]))
        self.root.iconphoto(True, self._icon_photo)
        self.build()
        self.place_window()
        self.apply_pin()

        self.icon = pystray.Icon(APP, ICONS["searching"], APP, menu=pystray.Menu(
            pystray.MenuItem("버튼 보기", lambda: self.events.put(("show",)), default=True),
            pystray.MenuItem(lambda item: self.status, None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("버튼 설정 열기", lambda: open_path(kindeck.CONFIG)),
            pystray.MenuItem("기록 보기", lambda: open_path(LOG_FILE)),
            pystray.MenuItem("윈도우 시작 시 실행", self.toggle_autostart,
                             checked=lambda item: autostart_enabled(),
                             visible=kindeck.SYSTEM == "windows"),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("종료", lambda: self.events.put(("quit",))),
        ))

    @staticmethod
    def _png(img):
        import base64
        import io
        buf = io.BytesIO()
        img.save(buf, "PNG")
        return base64.b64encode(buf.getvalue())

    def build(self):
        body = tk.Frame(self.root, bg=THEME["bg"])
        body.pack(fill="both", expand=True, padx=1, pady=1)   # 바깥 1px = 테두리

        # 제목 표시줄: 끌어서 창 이동
        bar = tk.Frame(body, bg=THEME["bar"], height=28)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        self.logo_photo = tk.PhotoImage(data=self._png(ICONS["connected"].resize((14, 14), Image.LANCZOS)))
        logo = tk.Label(bar, image=self.logo_photo, bg=THEME["bar"])
        logo.pack(side="left", padx=(8, 4))
        title = tk.Label(bar, text="Kindeck", bg=THEME["bar"], fg=THEME["text"], font=(FONT, 8, "bold"))
        title.pack(side="left")
        self.dot = tk.Canvas(bar, width=6, height=6, bg=THEME["bar"], highlightthickness=0)
        self.dot_item = self.dot.create_oval(0, 0, 6, 6, fill=COLORS["searching"], outline="")
        self.dot.pack(side="left", padx=(8, 4))
        self.status_label = tk.Label(bar, text=self.status, bg=THEME["bar"], fg=THEME["sub"], font=(FONT, 7),
                                     anchor="w", width=1)    # width=1: 긴 명령이 와도 창이 늘지 않게
        self.status_label.pack(side="left", fill="x", expand=True)

        BarButton(bar, "close", self.hide, hover=THEME["danger"]).pack(side="right", fill="y")
        BarButton(bar, "min", self.hide).pack(side="right", fill="y")
        BarButton(bar, "settings", lambda: open_path(kindeck.CONFIG)).pack(side="right", fill="y")
        self.pin_button = BarButton(bar, "pin", self.toggle_pin)
        self.pin_button.pack(side="right", fill="y")
        for w in (bar, logo, title, self.status_label, self.dot):
            w.bind("<Button-1>", self.drag_start)
            w.bind("<B1-Motion>", self.drag_move)
            w.bind("<ButtonRelease-1>", lambda e: self.remember_position())

        # 버튼 15칸
        grid = tk.Frame(body, bg=THEME["bg"], padx=6, pady=6)
        grid.pack()
        self.cells = {}
        for row in range(ROWS):
            for col in range(COLS):
                n = row * COLS + col + 1
                cell = Cell(grid, n, self.click, self.hover)
                cell.grid(row=row, column=col, padx=2, pady=2)
                self.cells[str(n)] = cell
        self.error_label = tk.Label(body, bg=THEME["bg"], fg=COLORS["error"], font=(FONT, 8),
                                    wraplength=380, justify="left")
        self.error_label.pack(fill="x", padx=8)

    # ----- 창 이동, 위치 기억 -----
    def drag_start(self, e):
        self._drag = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())

    def drag_move(self, e):
        dx, dy = self._drag
        self.root.geometry(f"+{e.x_root - dx}+{e.y_root - dy}")

    def remember_position(self):
        self.ui.update(x=self.root.winfo_x(), y=self.root.winfo_y())
        save_ui_state(self.ui)

    def place_window(self):
        self.root.update_idletasks()
        w, h = self.root.winfo_reqwidth(), self.root.winfo_reqheight()
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        vx, vy, vw, vh = 0, 0, sw, sh                # 모니터 여러 대를 합친 범위 (윈도우)
        if kindeck.SYSTEM == "windows":
            import ctypes
            m = ctypes.windll.user32.GetSystemMetrics
            vx, vy, vw, vh = m(76), m(77), m(78), m(79)
        x, y = self.ui.get("x"), self.ui.get("y")
        if x is None or y is None or not (vx - w + 50 < x < vx + vw - 50 and vy <= y < vy + vh - 50):
            x, y = (sw - w) // 2, (sh - h) // 3      # 처음이거나 화면 밖이면 주 모니터 가운데
        self.root.geometry(f"+{x}+{y}")

    # ----- 화면 고정 -----
    def toggle_pin(self):
        self.pinned = not self.pinned
        self.ui["pinned"] = self.pinned
        save_ui_state(self.ui)
        self.apply_pin()

    def apply_pin(self):
        self.root.attributes("-topmost", self.pinned)
        self.pin_button.set_glyph("pinned" if self.pinned else "pin")
        self.pin_button.set_active(self.pinned)

    def round_corners(self):
        """윈도우 11이면 창 모서리를 둥글게. 그 밖에서는 아무 일도 안 한다."""
        if kindeck.SYSTEM != "windows":
            return
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            pref = ctypes.c_int(2)  # DWMWCP_ROUND
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(pref), ctypes.sizeof(pref))
        except (AttributeError, OSError):
            pass

    def hover(self, hint):
        """칸에 마우스를 올리면 위쪽 막대에 명령을, 내리면 연결 상태를 보인다."""
        self.hovering = hint
        self.status_label.config(text=hint or self.status, fg=THEME["text"] if hint else THEME["sub"])

    def hide(self):
        self.root.withdraw()

    def click(self, number):
        log.info(f"{number}번: 창에서 클릭")
        self.cells[number].flash()
        kindeck.press(number)

    # ----- 설정 파일 다시 읽기 (바뀌었을 때만) -----
    def reload_config(self, force=False):
        try:
            mtime = kindeck.CONFIG.stat().st_mtime
        except OSError:
            mtime = None
        if mtime == self.config_mtime and not force:
            return
        self.config_mtime = mtime
        try:
            buttons = kindeck.load_config().get("buttons", {})
        except (OSError, ValueError) as e:
            self.error_label.config(text=f"buttons.json을 읽지 못함: {e}")
            return
        self.error_label.config(text="")
        for n, cell in self.cells.items():
            cell.show(buttons.get(n))
        extra = sorted(set(buttons) - set(self.cells), key=lambda k: (len(k), k))
        if extra:
            self.error_label.config(text=f"없는 버튼 번호라 무시됨: {', '.join(extra)}")

    # ----- 다른 스레드에서 오는 일 처리 -----
    def poll(self):
        try:
            while True:
                kind, *args = self.events.get_nowait()
                if kind == "show":
                    self.show_window()
                elif kind == "press" and args[0] in self.cells:
                    self.cells[args[0]].flash()
                elif kind == "status":
                    state, text = args
                    if not getattr(self, "hovering", None):
                        self.status_label.config(text=text)
                    self.dot.itemconfig(self.dot_item, fill=COLORS[state])
                elif kind == "quit":
                    self.quit()
                    return
        except queue.Empty:
            pass
        self.reload_config()
        self.root.after(150, self.poll)

    def show_window(self):
        self.reload_config(force=True)
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", True)    # 다른 창 뒤에 숨지 않게 잠깐 맨 위로
        self.root.after(200, self.apply_pin)      # 고정이 아니면 원래대로
        self.root.focus_force()
        self.round_corners()

    def set_state(self, state, text):
        self.status = text
        self.icon.icon = ICONS[state]
        self.icon.title = f"{APP}: {text}"
        self.icon.update_menu()
        self.events.put(("status", state, text))

    def on_status(self, port):
        if port:
            self.set_state("connected", f"{port} 연결됨")
        else:
            self.set_state("searching", "우노 찾는 중")

    def worker(self):
        while True:
            try:
                kindeck.run(self.on_status, lambda n: self.events.put(("press", n)))
            except Exception as e:  # buttons.json 문법 오류 등. 고칠 때까지 다시 시도
                log.exception("오류")
                self.set_state("error", f"설정 오류: {e}")
                time.sleep(kindeck.RETRY)

    def listen(self):
        while True:
            try:
                conn, _ = self.server.accept()
                with conn:
                    if conn.recv(16) == b"show":
                        self.events.put(("show",))
            except OSError:
                return

    def toggle_autostart(self, icon, item):
        set_autostart(not autostart_enabled())

    def quit(self):
        log.info("종료")
        self.icon.stop()
        self.server.close()
        self.root.destroy()

    def run(self, hidden):
        if hidden:
            self.root.withdraw()
        else:
            self.show_window()
        self.icon.run_detached()
        self.icon.visible = True
        self.set_state("searching", "우노 찾는 중")
        threading.Thread(target=self.worker, daemon=True).start()
        threading.Thread(target=self.listen, daemon=True).start()
        self.root.after(150, self.poll)
        self.root.mainloop()


def main():
    handler = RotatingFileHandler(LOG_FILE, maxBytes=512_000, backupCount=1, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s", "%Y-%m-%d %H:%M:%S"))
    logging.basicConfig(level=logging.INFO, handlers=[handler])
    server = claim_instance()
    if server is None:
        return
    if kindeck.SYSTEM == "windows":
        try:  # 고해상도 화면에서 글자가 흐리지 않게
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    kindeck.QUIET = True
    log.info("시작")
    App(server).run(hidden="--hidden" in sys.argv)


if __name__ == "__main__":
    main()
