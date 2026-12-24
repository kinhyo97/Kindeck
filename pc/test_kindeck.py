"""우노 없이 하는 시험. 실행: python test_kindeck.py"""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import serial

import kindeck


class KindeckTest(unittest.TestCase):
    def test_parse(self):
        for line, want in [("1 down\r\n", "1"), ("15 down", "15"), ("1 up", None),
                           ("ready", None), ("", None), ("\ufffd down", None)]:
            self.assertEqual(kindeck.parse(line), want, line)

    def test_for_system(self):
        value = {"windows": "w", "linux": "l"}
        for system, want in [("windows", "w"), ("linux", "l"), ("darwin", None)]:
            with patch.object(kindeck, "SYSTEM", system):
                self.assertEqual(kindeck.for_system(value), want)
                self.assertEqual(kindeck.for_system("git pull"), "git pull")

    def test_find_port(self):
        other = SimpleNamespace(device="COM1", vid=None)
        uno = SimpleNamespace(device="/dev/ttyACM0", vid=0x2341)
        with patch.object(kindeck.list_ports, "comports", return_value=[other, uno]):
            self.assertEqual(kindeck.find_port("auto"), "/dev/ttyACM0")
            self.assertEqual(kindeck.find_port("COM7"), "COM7")
        with patch.object(kindeck.list_ports, "comports", return_value=[other]):
            self.assertIsNone(kindeck.find_port("auto"))

    def test_shipped_config(self):
        for number, button in kindeck.load_config()["buttons"].items():
            self.assertTrue(number.isdecimal())
            self.assertTrue(button["name"] and (button.get("open") or button.get("command")))

    def test_normalize_target(self):
        for text, want in [("https://a.com/x?a=1&b=2", "https://a.com/x?a=1&b=2"), (" naver.com ", "https://naver.com"),
                           ("naver.com/a.html", "https://naver.com/a.html"), ("한글.kr", "https://한글.kr"),
                           ("a.com/?next=http://b.com", "https://a.com/?next=http://b.com"),
                           ("localhost:3000/a", "http://localhost:3000/a"), ("127.0.0.1:80", "http://127.0.0.1:80")]:
            self.assertEqual(kindeck.normalize_target(text), want)
        for text in ["", "abc", "a b.com", "https://", "ftp://a.com", "mailto:a@b.com", "javascript:alert(1)",
                     "none.html", "C:\\none\\a.html", "C:\\Windows\\notepad.exe"]:
            with self.assertRaises(ValueError, msg=text):
                kindeck.normalize_target(text)
        with tempfile.TemporaryDirectory() as d:
            page = Path(d, "내 페이지 #1.html")
            page.write_text("hi", encoding="utf-8")
            for text in [str(page), f'"{page}"', page.as_uri()]:
                self.assertEqual(kindeck.normalize_target(text), str(page))
            self.assertEqual(kindeck.default_name(str(page)), "내 페이지 #1")
        self.assertEqual(kindeck.default_name("https://www.netflix.com/browse"), "netflix.com")

    def test_save_and_open(self):
        with tempfile.TemporaryDirectory() as d, patch.object(kindeck, "CONFIG", Path(d, "buttons.json")):
            old = {"name": "메모장", "command": {"windows": "w", "linux": "l"}, "folder": ""}
            kindeck.CONFIG.write_text(json.dumps({"port": "COM7", "buttons": {"10": old, "2": old}}), encoding="utf-8")
            page = Path(d, "a.html")
            page.write_text("hi", encoding="utf-8")
            kindeck.save_button("3", {"name": "웹", "open": "https://a.com/?a=1&b=2"})
            kindeck.save_button("4", {"name": "파일", "open": str(page)})
            kindeck.save_button("5", {"name": "없는 파일", "open": str(page) + "x"})
            kindeck.save_button("2", None)
            config = kindeck.load_config()
            self.assertEqual((config["port"], list(config["buttons"]), config["buttons"]["10"]),
                             ("COM7", ["3", "4", "5", "10"], old))
            with patch.object(kindeck, "SYSTEM", "windows"), \
                 patch.object(kindeck.os, "startfile", create=True) as start:
                for n in "345":     # 5번은 기록만 남기고 넘어간다
                    kindeck.press(n)
            self.assertEqual([c.args[0] for c in start.call_args_list], ["https://a.com/?a=1&b=2", str(page)])
            kindeck.CONFIG.write_text("{깨짐", encoding="utf-8")
            with self.assertRaises(ValueError):
                kindeck.save_button("1", old)
            self.assertEqual(kindeck.CONFIG.read_text(encoding="utf-8"), "{깨짐")

    def test_press_and_reconnect(self):
        """첫 연결은 실패, 다시 연결된 뒤 1번만 실행되고 잘못된 설정에도 멈추지 않는다."""
        with tempfile.TemporaryDirectory() as d:
            config = Path(d, "buttons.json")
            config.write_text(json.dumps({"port": "FAKE", "buttons": {
                "1": {"name": "ok", "command": "echo hit", "folder": d},
                "3": {"name": "bad folder", "command": "echo x", "folder": d + "/none"},
                "4": {"name": "no command", "command": {"other": "x"}},
            }}), encoding="utf-8")
            lines = [b"ready\r\n", b"1 down\r\n", b"1 up\r\n", b"", b"2 down\r\n",
                     b"3 down\r\n", b"4 down\r\n", b"\xff\r\n", b"1 down\r\n", KeyboardInterrupt]
            real_popen, outputs = kindeck.subprocess.Popen, []

            def popen(*args, **kw):
                p = real_popen(*args, stdout=-1, **kw)
                outputs.append(p.communicate()[0].strip())

            with patch.object(kindeck, "CONFIG", config), \
                 patch.object(kindeck.time, "sleep"), \
                 patch.object(kindeck.subprocess, "Popen", popen), \
                 patch.object(kindeck.serial, "Serial") as port:
                port.return_value.__enter__.return_value.readline.side_effect = lines
                port.return_value.__exit__.return_value = False
                port.side_effect = [serial.SerialException("busy"), port.return_value]
                with self.assertRaises(KeyboardInterrupt):
                    kindeck.main()
            self.assertEqual(outputs, [b"hit", b"hit"])


if __name__ == "__main__":
    unittest.main()
