from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from activation import change, START, BLOCK

class Activation(unittest.TestCase):
    def test_roundtrip(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"rules"
            original=b"subscription-based 80% 95%\r\ncustom"
            p.write_bytes(original)
            change(p,"install")
            change(p,"install")
            self.assertEqual(p.read_bytes(),original+BLOCK)
            p.write_bytes(p.read_bytes()+b"later")
            change(p,"remove")
            self.assertEqual(p.read_bytes(),original+b"later")

    def test_refuse_conflict(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"rules"
            for raw in (START,BLOCK*2,BLOCK.replace(b"0.6",b"custom"),b"no limits"):
                p.write_bytes(raw)
                with self.assertRaises(ValueError):
                    change(p,"install")
                self.assertEqual(p.read_bytes(),raw)
