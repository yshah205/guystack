import subprocess
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().with_name("guystack")


class Project(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        subprocess.run(["git","init","-q"],cwd=self.root,check=True)

    def cli(self,*args,ok=True):
        p=subprocess.run([CLI,*args],cwd=self.root,capture_output=True,text=True)
        self.assertEqual(p.returncode==0,ok,p.stderr)
        return p.stdout

    def test_notes(self):
        self.cli("init")
        path=self.root/".guystack/verification.md"
        path.write_text("custom")
        self.cli("init")
        self.assertEqual(path.read_text(),"custom")
        self.assertIn("verification.md",self.cli("context"))

    def test_link(self):
        (self.root/".guystack").symlink_to(self.root)
        self.cli("init",ok=False)
        self.assertFalse((self.root/"architecture.md").exists())

    def test_impact(self):
        for name,text in {"pkg/a.py":"from . import b","pkg/b.py":"import a",
                          "caller.py":"from pkg import b","x.ts":"import './lib'",
                          "lib/index.ts":"export {n} from './item.js'",
                          "lib/item.ts":"export const n=1"}.items():
            p=self.root/name
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text(text)
        subprocess.run(["git","add","."],cwd=self.root,check=True)
        self.assertIn("Direct 'pkg/b.py'",self.cli("impact","pkg/a.py"))
        self.assertIn("Indirect (2) 'caller.py'",self.cli("impact","pkg/a.py"))
        self.assertIn("Direct 'pkg/a.py'",self.cli("impact","pkg/b.py"))
        self.assertIn("Indirect (2) 'x.ts'",self.cli("impact","lib/item.ts"))
        self.cli("impact","../file",ok=False)
