import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from checkin import chatglm, baiduwangpan
from custom import daily_summary as summary
from custom.utils import create_session


class Offline(unittest.TestCase):
    def test_cookie(self):
        with create_session("a=x==;b=y") as session:
            self.assertEqual(session.cookies.get_dict(), {"a": "x==", "b": "y"})

    def test_accounts(self):
        with patch.dict(os.environ, {
            "BAIDU_COOKIE_1": "a", "BAIDU_COOKIE_2": "b",
            "CHECKIN_BAIDUWANGPAN_1_TASK_SIGN_SALT": "first",
            "CHECKIN_BAIDUWANGPAN_2_TASK_SIGN_SALT": "second",
        }, clear=True):
            self.assertEqual(baiduwangpan.task_salt("b"), "second")
            self.assertEqual(baiduwangpan.task_salt("a"), "first")

    def test_cache(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "state"
            chatglm.write_private(path, "one")
            with patch("os.replace", side_effect=OSError), self.assertRaises(OSError):
                chatglm.write_private(path, "two")
            self.assertEqual(path.read_text(), "one")
            self.assertEqual(list(path.parent.iterdir()), [path])
            if os.name == "posix":
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    @patch.object(summary, "API_BASE", "mock")
    @patch.object(summary, "TOKEN", "mock")
    @patch.object(summary, "api")
    @patch("builtins.print")
    def test_pages(self, _, api):
        page = [{"id": i} for i in range(200)]
        api.side_effect = [page, [{"id": 200}], {}]
        self.assertEqual(summary.main(), 0)
        self.assertIn("page=2", api.call_args_list[1].args[1])
        self.assertIn("201 个", api.call_args.args[2]["content"])
        api.side_effect = [page, page]
        with self.assertRaises(RuntimeError):
            summary.main()

    def test_bilibili_missing_credentials(self):
        import subprocess
        import sys
        env = dict(os.environ, BILIBILI_COOKIE="", PYTHONUTF8="1")
        result = subprocess.run([sys.executable, "QinglongScripts/Bilibili.py"],
                                capture_output=True, env=env, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"BILIBILI_COOKIE", result.stderr)

    def test_tls(self):
        for filename in ["checkin/workbuddy_daily.py", "custom/modelscope_daily.py"]:
            self.assertNotRegex(Path(filename).read_text(encoding="utf-8"), r"verify\s*=\s*False")
