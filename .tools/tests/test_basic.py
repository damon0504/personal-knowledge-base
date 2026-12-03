"""仅在临时库中运行，使用合成身份。"""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[2]


class Smoke(unittest.TestCase):
    def test_external_caller(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "kb"
            root.mkdir()
            for name in ("context", "topics", ".tools"):
                shutil.copytree(SOURCE/name, root/name, ignore=shutil.ignore_patterns("runtime","__pycache__"))
            for name in ("AGENTS.md","README.md",".gitignore"):
                shutil.copyfile(SOURCE/name,root/name)

            def git(*args):
                return subprocess.check_output(["git",*args],cwd=root).strip()

            def call(*args):
                p = subprocess.run([sys.executable,root/".tools/vault.py",*args,"--json"],cwd=temp,capture_output=True)
                result = json.loads(p.stdout)
                self.assertEqual(p.returncode,0,result["message"])
                return result

            git("init","-qb","main")
            git("config","user.name","Fixture")
            git("config","user.email","fixture@example.invalid")
            git("add","--",".")
            git("commit","-qm","fixture")
            self.assertEqual(call("status")["state"],"READY")
            lock = call("begin","--source","fixture","--task","manual","--purpose","合成自测")
            (root/"topics/示例.md").write_text("合成自测\n")
            result = call("finish","--token",lock["token"],"--message","记录合成示例")
            self.assertEqual(result["commit"],git("rev-parse","HEAD").decode())
            self.assertEqual(result["changed_paths"],["topics/示例.md"])
            self.assertEqual(call("status")["state"],"READY")


if __name__ == "__main__":
    unittest.main()
