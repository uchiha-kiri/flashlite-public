"""Offline contracts for both variants of the local CEF home page."""
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "assets/start.html").read_text(encoding="utf-8-sig")


class HomeParser(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.nodes = []
        self.feed(page)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))


class HomeTest(unittest.TestCase):
    def test_recorder_packaging(self):
        # Apply the actual two substitutions used by package.ps1. Both use
        # literal replacements and a pattern common to Python and PowerShell.
        recipe = (ROOT / "package.ps1").read_text(encoding="utf-8-sig")
        rules = re.findall(r"\$recorderHome = \$recorderHome -replace '([^']+)', '([^']*)'", recipe)
        self.assertEqual(len(rules), 2)
        recorder = HOME
        for pattern, replacement in rules:
            recorder = re.sub(pattern, replacement, recorder)
        self.assertNotRegex(recorder, "课程表|日常任务|自动化|快速使用说明|full-only|data-recorder-only|模块更新")
        for term in ["录制操作", "重放操作", "键鼠录制版", "按 F8 停止"]:
            self.assertIn(term, recorder)
        self.check_navigation(recorder)

    def test_full_home(self):
        self.check_navigation(HOME)
        for term in ["离线预检", "签名验证", "增量更新", "版本回退", "恢复课程表", "主界面"]:
            self.assertIn(term, HOME)
        self.assertRegex(HOME, r"<details><summary>历史更新[^<]*</summary>\s*<time")
        self.assertIn('href="../快速使用说明.txt"', HOME)
        self.assertEqual(HOME.count("<!-- full-only -->"), HOME.count("<!-- /full-only -->"))

    def check_navigation(self, page):
        nodes = HomeParser(page).nodes
        ids = {attrs["id"] for _, attrs in nodes if "id" in attrs}
        jumps = {attrs["data-jump"] for tag, attrs in nodes if tag == "button"}
        self.assertEqual(jumps, {"quick-start", "updates"})
        self.assertTrue(jumps <= ids)
        self.assertIn("section.scrollIntoView", page)
        # Native open-swf/diagnostics actions require the exact home URL
        # as the origin. In-page navigation must leave the URL untouched.
        self.assertNotRegex(page, r'href="#|location\.|pushState|replaceState')
        actions = {attrs["href"] for tag, attrs in nodes
                   if tag == "a" and attrs.get("target") == "_blank" and "#" in attrs["href"]}
        self.assertEqual(actions, {"start.html#open-swf", "start.html#diagnostics"})
        for tag, attrs in nodes:
            if tag not in ("a", "img"):
                continue
            link = attrs.get("href") or attrs["src"]
            if link.startswith("https://"):
                self.assertEqual(link, "https://huoying.qq.com/server/website/")
            else:
                self.assertTrue((ROOT / "assets" / link.split("#")[0]).is_file(), link)


if __name__ == "__main__":
    unittest.main()
