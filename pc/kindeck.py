"""
Kindeck PC 프로그램 (윈도우, 리눅스)
우노가 보낸 버튼 신호("1 down")를 받아 buttons.json의 명령을 실행한다. 끝내기: Ctrl+C

buttons.json
  port            "auto"면 우노를 자동으로 찾는다. 직접 지정: "COM4", "/dev/ttyACM0"
  command, folder 글자 하나면 양쪽 공통. 다르면 {"windows": "...", "linux": "..."}
  고치면 다음에 누를 때 바로 반영된다 (port는 다시 연결할 때).
"""
import json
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
            print(f"{number}번: 설정 없음")
            return
        command = for_system(button["command"])
        if not command:
            print(f"{number}번: {SYSTEM}용 명령 없음")
            return
        folder = for_system(button.get("folder"))
        cwd = Path(folder).expanduser() if folder else None
        print(f"{number}번: {button['name']} -> {command}")
        # start_new_session: 리눅스에서 Ctrl+C로 끝낼 때 실행한 명령까지 꺼지지 않게
        subprocess.Popen(command, shell=True, cwd=cwd, start_new_session=True)
    except (OSError, ValueError, KeyError) as e:
        print(f"{number}번 실행 실패: {e!r}")


def main():
    while True:
        port = find_port(load_config().get("port", "auto"))
        if port is None:
            print("우노를 못 찾음, 3초 뒤 다시 시도")
            time.sleep(3)
            continue
        try:
            with serial.Serial(port, BAUD, timeout=1) as uno:
                print(f"{port} 연결됨. 버튼을 누르세요. (끝내기: Ctrl+C)")
                while True:
                    number = parse(uno.readline().decode("utf-8", "replace"))
                    if number:
                        press(number)
        except serial.SerialException as e:
            print(f"{port} 연결 안 됨, 3초 뒤 다시 시도: {e}")
            time.sleep(3)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("끝")
