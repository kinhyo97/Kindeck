"""
Kindeck PC 프로그램 (윈도우, 리눅스)
우노가 보낸 버튼 신호("1 down")를 받아 buttons.json의 명령을 실행한다. 끝내기: Ctrl+C
트레이 아이콘으로 백그라운드에서 돌리려면 tray.py를 쓴다.

buttons.json
  port            "auto"면 우노를 자동으로 찾는다. 직접 지정: "COM4", "/dev/ttyACM0"
  command, folder 글자 하나면 양쪽 공통. 다르면 {"windows": "...", "linux": "..."}
  고치면 다음에 누를 때 바로 반영된다 (port는 다시 연결할 때).
"""
import json
import logging
import platform
import subprocess
import time
from pathlib import Path

import serial
from serial.tools import list_ports

CONFIG = Path(__file__).with_name("buttons.json")
BAUD = 9600
UNO_VENDORS = {0x2341, 0x2A03, 0x1A86}  # Arduino, Arduino.org, CH340 호환 보드
SYSTEM = platform.system().lower()      # "windows" 또는 "linux"
RETRY = 3                               # 다시 연결할 때까지 기다리는 초
QUIET = False                           # True면 명령을 창 없이, 출력 없이 실행 (트레이용)

log = logging.getLogger("kindeck")


def load_config():
    return json.loads(CONFIG.read_text(encoding="utf-8-sig"))


def for_system(value):
    """운영체제별로 나눠 적은 값이면 지금 운영체제 것을 고른다. 없으면 None."""
    return value.get(SYSTEM) if isinstance(value, dict) else value


def find_port(setting):
    if setting != "auto":
        return setting
    for p in list_ports.comports():
        if p.vid in UNO_VENDORS:
            return p.device
    return None


def parse(line):
    """'1 down' -> '1'. 누름이 아닌 줄(ready, up, 깨진 글자)은 None."""
    parts = line.split()
    if len(parts) == 2 and parts[0].isdecimal() and parts[1] == "down":
        return parts[0]
    return None


def press(number):
    try:
        button = load_config()["buttons"].get(number)
        if button is None:
            log.warning(f"{number}번: 설정 없음")
            return
        command = for_system(button["command"])
        if not command:
            log.warning(f"{number}번: {SYSTEM}용 명령 없음")
            return
        folder = for_system(button.get("folder"))
        cwd = Path(folder).expanduser() if folder else None
        log.info(f"{number}번: {button['name']} -> {command}")
        quiet = {}
        if QUIET:  # 콘솔이 없으니 명령 출력은 버리고, 윈도우에서는 검은 창도 띄우지 않는다
            quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        # start_new_session: 리눅스에서 Ctrl+C로 끝낼 때 실행한 명령까지 꺼지지 않게
        subprocess.Popen(command, shell=True, cwd=cwd, start_new_session=True, **quiet)
    except (OSError, ValueError, KeyError) as e:
        log.error(f"{number}번 실행 실패: {e!r}")


def run(on_status=lambda port: None, on_press=lambda number: None):
    """우노에 연결해 버튼을 기다린다. 끝나지 않는다.
    연결되면 on_status(포트), 끊기면 on_status(None). 버튼이 눌리면 on_press(번호)."""
    while True:
        port = find_port(load_config().get("port", "auto"))
        if port is None:
            log.info(f"우노를 못 찾음, {RETRY}초 뒤 다시 시도")
            on_status(None)
            time.sleep(RETRY)
            continue
        try:
            with serial.Serial(port, BAUD, timeout=1) as uno:
                log.info(f"{port} 연결됨. 버튼을 누르세요.")
                on_status(port)
                while True:
                    number = parse(uno.readline().decode("utf-8", "replace"))
                    if number:
                        on_press(number)
                        press(number)
        except serial.SerialException as e:
            log.warning(f"{port} 연결 안 됨, {RETRY}초 뒤 다시 시도: {e}")
            on_status(None)
            time.sleep(RETRY)


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    run()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("끝")
