"""Exercise actual browser copy/download controls against the production build.

No external requests. Run after npm run build, with the same Playwright runtime
as browser_playground.py. SCREENSHOTS optionally saves the public example view.
"""
import json
import os
from pathlib import Path
import subprocess
import unittest
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SITE = "http://127.0.0.1:4321"


def stop(process):
    process.terminate()
    process.wait(timeout=5)
    process.stdout.close()


class ExportBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        preview = subprocess.Popen(["node", "scripts/preview.mjs"], cwd=ROOT,
                                   stdout=subprocess.PIPE, text=True)
        cls.addClassCleanup(stop, preview)
        if SITE not in preview.stdout.readline():
            raise RuntimeError("Local preview did not start")
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"), args=["--disable-gpu"])
        cls.addClassCleanup(cls.browser.close)
        cls.records = json.loads((ROOT / "dist/library.json").read_bytes())["records"]
        print("Chromium " + cls.browser.version + "; real record exports, no external traffic", flush=True)

    def page(self, *, narrow=False, denied=False):
        context = self.browser.new_context(viewport={"width": 390 if narrow else 1280, "height": 960},
            permissions=["clipboard-read", "clipboard-write"], reduced_motion="reduce", service_workers="block")
        self.addCleanup(context.close)
        page = context.new_page()
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(SITE + "/") else route.abort())
        if denied:
            page.add_init_script("Object.defineProperty(navigator, 'clipboard', {value: {writeText: async () => { throw new DOMException('Denied', 'NotAllowedError'); }}})")
        return page

    def test_all_six_kinds_copy_and_download_all_three_formats(self):
        page = self.page()
        fetches = []
        page.on("request", lambda request: fetches.append(request.url)
                if request.resource_type == "fetch" and "/exports/v1/" in request.url else None)
        for kind in ("workflow", "role", "sop", "company", "enterprise", "graph"):
            row = next(r for r in self.records if r["kind"] == kind)
            before = len(fetches)
            page.goto(SITE + urlsplit(row["url"]).path)
            controls = page.get_by_role("region", name="Export this record")
            expect(controls).to_be_visible()
            self.assertEqual(len(fetches), before, "Opening the page must not fetch an export")
            for format, label in (("md", "Markdown"), ("yaml", "YAML"), ("json", "JSON")):
                with self.subTest(kind=kind, format=format):
                    controls.get_by_label("Export", exact=True).select_option(format)
                    expected = (ROOT / "dist/exports/v1" / (row["path"][:-5] + "." + format)).read_bytes()
                    controls.get_by_role("button", name=f"Copy {label} export").click()
                    expect(controls.get_by_role("status")).to_have_text(label + " copied.")
                    self.assertEqual(page.evaluate("navigator.clipboard.readText()"), expected.decode())
                    with page.expect_download() as download:
                        controls.get_by_role("link", name="Download", exact=True).click()
                    self.assertEqual(download.value.suggested_filename, row["id"] + "." + format)
                    self.assertEqual(download.value.path().read_bytes(), expected)
            self.assertEqual(len(fetches), before + 3)

    def test_unlisted_dom_option_cannot_change_the_download_extension(self):
        page = self.page()
        page.goto(SITE + "/graphs/harvest-network")
        controls = page.get_by_role("region", name="Export this record")
        selector = controls.get_by_label("Export", exact=True)
        selector.select_option("json")
        selector.evaluate("element => element.add(new Option('Unlisted', 'unlisted-format'))")
        selector.select_option("unlisted-format")
        expect(selector).to_have_value("md")
        download = controls.get_by_role("link", name="Download", exact=True)
        expect(download).to_have_attribute("href", "/exports/v1/graphs/harvest-network.md")
        expect(download).to_have_attribute("download", "harvest-network.md")
        controls.get_by_role("button", name="Copy Markdown export").click()
        expect(controls.get_by_role("status")).to_have_text("Markdown copied.")
        expected = (ROOT / "dist/exports/v1/graphs/harvest-network.md").read_text()
        self.assertEqual(page.evaluate("navigator.clipboard.readText()"), expected)

    def test_narrow_layout_accessibility_and_clipboard_denial(self):
        page = self.page(narrow=True, denied=True)
        page.goto(SITE + "/graphs/harvest-network")
        controls = page.get_by_role("region", name="Export this record")
        expect(controls).to_be_visible()
        controls.get_by_role("button", name="Copy Markdown export").click()
        expect(controls.get_by_role("status")).to_contain_text("Use Download")
        expect(controls.get_by_role("link", name="Download", exact=True)).to_be_visible()
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
        page.add_script_tag(content=(ROOT / "node_modules/axe-core/axe.min.js").read_text())
        violations = page.evaluate("async () => (await axe.run('.record-exports', {runOnly: {type: 'tag', values: ['wcag2a','wcag2aa','wcag21aa']}})).violations")
        self.assertEqual(violations, [])
        if folder := os.getenv("SCREENSHOTS"):
            target = Path(folder)
            target.mkdir(parents=True, exist_ok=True)
            controls.screenshot(path=str(target / "record-export-mobile.png"))


if __name__ == "__main__":
    unittest.main()
