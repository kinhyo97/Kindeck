# Kindeck

버튼 12개(4열 × 3행)짜리 매크로 패드. 버튼을 누르면 PC에서 `git pull`, `docker compose down` 같은 명령이 실행된다.
구성: 버튼 + 아두이노 우노 R3 + USB 케이블 + PC 프로그램(Python).

## 준비물

| 항목 | 버전 |
|---|---|
| [Arduino IDE 2](https://www.arduino.cc/en/software) | 보드 관리자에서 **Arduino AVR Boards 1.8.6** 설치 |
| Python | 3.10 이상 |

## 1. 우노에 코드 올리기

1. Arduino IDE에서 `kindeck/kindeck.ino`를 연다.
2. 보드는 **Arduino Uno**, 포트는 우노가 꽂힌 COM 포트를 고른다.
3. 업로드(→) 버튼을 누른다.

PC 프로그램이 켜져 있으면 업로드가 실패한다. 포트는 한 번에 한 프로그램만 쓸 수 있으니 먼저 끈다.

## 2. PC 프로그램

처음 한 번 (`Kindeck` 폴더에서):

```
# 윈도우
python -m venv .venv
.venv\Scripts\python -m pip install -r pc/requirements.txt

# 리눅스
python3 -m venv .venv
.venv/bin/python -m pip install -r pc/requirements.txt
sudo usermod -aG dialout $USER    # 포트 권한. 로그아웃 후 다시 로그인 (아치 계열은 uucp)
```

실행 (끝내기: Ctrl+C):

```
.venv\Scripts\python pc/kindeck.py    # 윈도우
.venv/bin/python pc/kindeck.py        # 리눅스
```

백그라운드(트레이 아이콘)로 실행 (윈도우):

```
.venv\Scripts\pythonw pc/tray.py          # 콘솔 창 없이 켜짐
.venv\Scripts\python pc/make_shortcut.py  # 바탕화면에 Kindeck 바로가기 만들기 (한 번만)
```

트레이 아이콘은 작업 표시줄 오른쪽 아래(`^` 안)에 있다. 초록 = 연결됨, 회색 = 우노 찾는 중, 빨강 = 설정 오류.
우클릭 메뉴: 버튼 설정, 기록 보기(`pc/kindeck.log`), 윈도우 시작 시 실행, 종료. 자동 실행을 켜면 로그인할 때 킨덱 창이 열린다.

우노 없이 시험:

```
cd pc
../.venv/Scripts/python test_kindeck.py
```

## 3. 버튼 설정

### 웹 주소, HTML 파일 등록

1. 킨덱 창에서 톱니바퀴를 누른다. 빈 칸을 클릭하거나 등록된 칸을 우클릭하면 그 버튼이 선택된 채로 열린다.
2. 버튼 번호를 고르고 웹 주소를 적거나 **HTML 찾기**로 파일을 고른다.
3. **저장**을 누른다. 버튼을 누르면 기본 브라우저로 열린다.

끌어다 놓기: 브라우저의 링크나 주소, HTML 파일을 킨덱 창의 칸에 놓는다. 빈 칸이면 바로 등록되고,
이미 등록된 칸이면 설정 창이 열리니 확인하고 **저장**을 누른다. 설정 창에 놓아도 된다.

### 명령 등록 (파일 직접 수정)

`pc/buttons.json`에 버튼 번호별로 적는다. 고치면 다음에 누를 때 바로 반영된다.

```json
{
  "port": "auto",
  "buttons": {
    "1": {
      "name": "메모장",
      "command": { "windows": "start notepad", "linux": "gedit" },
      "folder": ""
    }
  }
}
```

- `port`: `"auto"`면 우노를 자동으로 찾는다. 직접 지정하려면 `"COM4"`, `"/dev/ttyACM0"`.
- `open`: 웹 주소나 HTML 파일 경로. 있으면 `command` 대신 이것을 연다. 설정 창에서 등록하면 이 항목으로 저장된다.
- `command`, `folder`: 운영체제 상관없이 같으면 글자 하나로, 다르면 `{"windows": ..., "linux": ...}`로 적는다.
- `folder`: 명령을 실행할 폴더. 비우면 현재 폴더.

## 4. VS Code 설정 (선택)

VS Code에서 `.ino`를 열면 `pinMode` 같은 아두이노 함수에 빨간 줄이 뜬다. 컴파일에는 문제없지만 없애려면
`.vscode/c_cpp_properties.json`을 만든다. 경로의 `<사용자>`와 버전은 자기 PC에 맞게 바꾼다.

```json
{
  "configurations": [
    {
      "name": "Arduino Uno",
      "includePath": [
        "C:/Users/<사용자>/AppData/Local/Arduino15/packages/arduino/hardware/avr/1.8.6/cores/arduino",
        "C:/Users/<사용자>/AppData/Local/Arduino15/packages/arduino/hardware/avr/1.8.6/variants/standard",
        "C:/Users/<사용자>/AppData/Local/Arduino15/packages/arduino/hardware/avr/1.8.6/libraries/**",
        "C:/Users/<사용자>/AppData/Local/Arduino15/packages/arduino/tools/avr-gcc/7.3.0-atmel3.6.1-arduino7/avr/include",
        "${workspaceFolder}/**"
      ],
      "forcedInclude": [
        "C:/Users/<사용자>/AppData/Local/Arduino15/packages/arduino/hardware/avr/1.8.6/cores/arduino/Arduino.h"
      ],
      "defines": ["ARDUINO=10607", "ARDUINO_AVR_UNO", "ARDUINO_ARCH_AVR", "F_CPU=16000000L", "__AVR_ATmega328P__"],
      "compilerPath": "C:/Users/<사용자>/AppData/Local/Arduino15/packages/arduino/tools/avr-gcc/7.3.0-atmel3.6.1-arduino7/bin/avr-g++.exe",
      "compilerArgs": ["-mmcu=atmega328p"],
      "cppStandard": "c++11",
      "intelliSenseMode": "gcc-x86"
    }
  ],
  "version": 4
}
```

그리고 `.vscode/settings.json`에 `{ "files.associations": { "*.ino": "cpp" } }`.
`.vscode/`는 PC마다 경로가 달라서 git에 올리지 않는다.

## 파일 위치

| 위치 | 내용 |
|---|---|
| `kindeck/kindeck.ino` | 우노 코드. 지금은 버튼 3개(D2~D4) 시험용 |
| `pc/kindeck.py` | PC 프로그램 (윈도우, 리눅스) |
| `pc/tray.py` | 트레이 프로그램, 버튼 창, 설정 창 |
| `pc/buttons.json` | 버튼별 이름, 주소, 명령, 폴더 |
| `pc/test_kindeck.py` | 우노 없이 하는 시험 |
| `case/Kindeck_v1_tub.stl`, `case/Kindeck_v1_plate.stl` | 3D 출력 파일 (몸통, 윗판) |
| `case/Kindeck_v1_출력용.zip` | 12버튼 케이스 출력용 STL 2개 묶음 |
| `case/Kindeck_v1_preview.png` | 4열 × 3행 케이스 미리보기 |
| `case/Kindeck_v1_치수도면.png` | 치수 도면 |
| `doc/구성도.png`, `doc/배선도.png` | 구성도, 배선도 |
