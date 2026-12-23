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
            for name in (".tools", "topics", "context"):
                (root/name).mkdir()
            for name in ("AGENTS.md", "README.md", "context/profile.md", "context/goals.md", "context/preferences.md"):
                (root/name).write_text("# 合成资料\n")
            for name in (".gitignore", ".tools/vault.py"):
                shutil.copyfile(SOURCE/name, root/name)
            (root/"topics/已有.md").write_text("合成旧资料\n")

            def git(*args):
                return subprocess.check_output(["git",*args],cwd=root).strip()

            def call(*args, code=0):
                p = subprocess.run([sys.executable,root/".tools/vault.py",*args,"--json"],cwd=temp,capture_output=True)
                result = json.loads(p.stdout)
                self.assertEqual(p.returncode,code,result["message"])
                return result

            git("init","-qb","main")
            git("config","user.name","Fixture")
            git("config","user.email","fixture@example.invalid")
            git("add","--",".")
            git("commit","-qm","fixture")
            self.assertEqual(call("status")["state"],"READY")
            lock = call("begin","--source","fixture","--task","manual","--purpose","合成自测")
            (root/"topics/示例.md").write_text("合成自测\n")
            busy = call("status",code=5)
            self.assertEqual(busy["state"],"BUSY")
            self.assertIn("recover --json",busy["message"])
            report = call("recover",code=5)
            self.assertEqual(report["transaction_id"],lock["transaction_id"])
            self.assertEqual(report["changed_paths"],["topics/示例.md"])
            self.assertIsNone(report["possible_commit"])
            self.assertNotIn(lock["token"],json.dumps(report))
            result = call("finish","--token",lock["token"],"--message","记录合成示例")
            self.assertEqual(result["commit"],git("rev-parse","HEAD").decode())
            self.assertEqual(result["changed_paths"],["topics/示例.md"])
            self.assertEqual(call("status")["state"],"READY")


if __name__ == "__main__":
    unittest.main()
