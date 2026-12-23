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
            self.assertTrue(button["name"] and button["command"])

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
