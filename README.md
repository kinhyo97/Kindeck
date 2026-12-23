# Kindeck

버튼 15개짜리 매크로 패드. 버튼을 누르면 PC에서 `git pull`, `docker compose down` 같은 명령이 실행된다.

버전 1 (2026-12-22 설계, 출력 전): 버튼 + 아두이노 우노 R3 + USB. 화면 없음. 버튼 표시는 스티커나 종이.

| 문서 | 내용 |
|---|---|
| [문서/구성도.md](문서/구성도.md) | 전체 구조와 신호 흐름 |
| [문서/배선도.md](문서/배선도.md) | 버튼 번호와 우노 핀 |
| [문서/설계방향.md](문서/설계방향.md) | 정한 것과 이유, 추정값, v2 계획 |
| [문서/작업순서.md](문서/작업순서.md) | 출력부터 조립까지 순서 |
| [케이스/Kindeck_v1_치수도면.png](케이스/Kindeck_v1_치수도면.png) | 치수 도면 |
| [케이스/Kindeck_v1_preview.png](케이스/Kindeck_v1_preview.png) | STL 프리뷰 |

출력할 파일: `케이스/Kindeck_v1_tub.stl` (몸통), `케이스/Kindeck_v1_plate.stl` (윗판).
`Kindeck_v1_assembled_preview.stl`은 확인용이라 출력하지 않는다.

## 프로그램

| 위치 | 내용 |
|---|---|
| `kindeck/kindeck.ino` | 우노 코드. 지금은 버튼 3개(D2~D4) 시험용 |
| `pc/kindeck.py` | PC 프로그램 (윈도우, 리눅스) |
| `pc/buttons.json` | 버튼별 이름, 명령, 폴더 |
| `pc/test_kindeck.py` | 우노 없이 하는 시험 |

처음 한 번 (`Kindeck` 폴더에서):

```
# 윈도우
python -m venv .venv
.venv\Scripts\python -m pip install -r pc/requirements.txt

# 리눅스
python3 -m venv .venv
.venv/bin/python -m pip install -r pc/requirements.txt
sudo usermod -aG dialout $USER    # 포트 권한. 로그아웃했다가 다시 로그인 (아치 계열은 uucp)
```

실행:

```
.venv\Scripts\python pc/kindeck.py    # 윈도우
.venv/bin/python pc/kindeck.py        # 리눅스
```

우노에 업로드할 때는 PC 프로그램을 먼저 끈다. 포트는 한 번에 한 프로그램만 쓸 수 있다.

아직 없는 것: 버튼 15개용 우노 코드, 길게 누르기, 트레이 아이콘, 설정 화면. 리눅스는 `test_kindeck.py`만 통과했고(WSL 우분투), 우노를 꽂은 시험은 아직이다.
