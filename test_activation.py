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
            for raw in (START,BLOCK*2,BLOCK.replace(b"0.7",b"custom"),b"no limits"):
                p.write_bytes(raw)
                with self.assertRaises(ValueError):
                    change(p,"install")
                self.assertEqual(p.read_bytes(),raw)

    def test_cli_checks_all_providers_before_installing(self):
        import os
        import subprocess
        import sys
        from activation import FILES

        with TemporaryDirectory() as directory:
            home = Path(directory)
            original = b"subscription-based 80% 95%\ncustom"
            for provider, content in (("codex", original), ("claude", START)):
                path = home / FILES[provider]
                path.parent.mkdir()
                path.write_bytes(content)
            result = subprocess.run(
                [sys.executable, "-B", str(Path(__file__).with_name("activation.py")),
                 "install", "codex", "claude"],
                env=dict(os.environ, HOME=directory), capture_output=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual((home / FILES["codex"]).read_bytes(), original)
            self.assertEqual((home / FILES["claude"]).read_bytes(), START)

    def test_cli_roundtrip_for_supported_providers(self):
        import os
        import subprocess
        import sys
        from activation import FILES

        with TemporaryDirectory() as directory:
            home = Path(directory)
            providers = ("codex", "claude", "gemini")
            originals = {}
            for provider in providers:
                path = home / FILES[provider]
                path.parent.mkdir()
                originals[path] = f"subscription-based 80% 95%\r\n{provider}".encode()
                path.write_bytes(originals[path])
                path.chmod(0o640)

            for mode in ("install", "install", "remove", "remove"):
                subprocess.run(
                    [sys.executable, "-B", str(Path(__file__).with_name("activation.py")),
                     mode, *providers],
                    env=dict(os.environ, HOME=directory), capture_output=True, check=True,
                )
                for path, original in originals.items():
                    self.assertEqual(path.read_bytes(),
                                     original + BLOCK if mode == "install" else original)
                    self.assertEqual(path.stat().st_mode & 0o777, 0o640)
