"""
바탕화면에 Kindeck 바로가기를 만든다 (윈도우). 누르면 트레이 프로그램이 켜진다.
실행: .venv\\Scripts\\python pc/make_shortcut.py
"""
import subprocess
import sys
from pathlib import Path

import tray

HERE = Path(__file__).resolve().parent
ICO = HERE / "kindeck.ico"


def main():
    tray.ICONS["connected"].save(ICO, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64)])
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    script = f"""
$desktop = [Environment]::GetFolderPath('Desktop')
$s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $desktop 'Kindeck.lnk'))
$s.TargetPath = '{pythonw}'
$s.Arguments = '"{HERE / "tray.py"}"'
$s.WorkingDirectory = '{HERE.parent}'
$s.IconLocation = '{ICO}'
$s.Description = 'Kindeck 매크로 패드'
$s.Save()
Join-Path $desktop 'Kindeck.lnk'
"""
    out = subprocess.run(["powershell", "-NoProfile", "-Command", script],
                         capture_output=True, text=True, check=True)
    print("만듦:", out.stdout.strip())


if __name__ == "__main__":
    main()
