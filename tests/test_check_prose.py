from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "human-writing" / "scripts" / "check_prose.py"
SPEC = importlib.util.spec_from_file_location("check_prose", SCRIPT)
assert SPEC and SPEC.loader
CHECK_PROSE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = CHECK_PROSE
SPEC.loader.exec_module(CHECK_PROSE)


class CheckProseTests(unittest.TestCase):
    def test_clean_taiwan_prose_passes(self) -> None:
        text = (
            "阿明把測試結果整理成一份表格。他先刪掉重複紀錄，再把三次失敗的原因寫在旁邊。"
            "團隊看完後改了流程，第二週少花了兩個小時。"
        )
        result = CHECK_PROSE.check_text(text)
        self.assertEqual(result.exit_code, 0)
        self.assertFalse(result.failures)
        self.assertEqual(result.counts["台灣用語"], 0)

    def test_hard_pivot_and_jargon_fail(self) -> None:
        text = "這不是一次普通更新，而是底層邏輯的全面重寫。"
        result = CHECK_PROSE.check_text(text)
        self.assertEqual(result.exit_code, 1)
        self.assertTrue(any("翻案句" in item for item in result.failures))
        self.assertTrue(any("黑話" in item for item in result.failures))

    def test_locale_issue_warns_by_default(self) -> None:
        text = "用户登录后可以保存设置，并复制粘贴链接。"
        result = CHECK_PROSE.check_text(text)
        self.assertEqual(result.exit_code, 0)
        self.assertGreater(result.counts["台灣用語"], 0)
        self.assertTrue(any("台灣繁中" in item for item in result.warnings))

    def test_locale_issue_fails_in_strict_mode(self) -> None:
        text = "这个软件支持多种视频格式，默认保存到文件夹。"
        result = CHECK_PROSE.check_text(text, strict_zh_tw=True)
        self.assertEqual(result.exit_code, 1)
        self.assertTrue(any("台灣繁中" in item for item in result.failures))

    def test_code_blocks_and_urls_are_ignored(self) -> None:
        text = "正常段落寫在這裡。\n\n```python\nsettings = {'用户': True}\n```\n\nhttps://example.com/用户"
        result = CHECK_PROSE.check_text(text, strict_zh_tw=True)
        self.assertEqual(result.counts["台灣用語"], 0)


if __name__ == "__main__":
    unittest.main()
