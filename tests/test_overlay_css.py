"""Guards against the 'harsh shadow cutoff' bug: if body (or html) clips overflow in a way that body ends up
clipping to its own box, soft shadows around a panel are cut off in a hard line."""
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
OVERLAYS = ["scoreboard.html", "card-viewer.html", "caster-overlay.html", "standings-display.html"]


def rules(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"@import[^;]*\)\s*;", "", css)
    return re.findall(r"([^{}]+)\{([^{}]*)\}", css)


def body_clips(css):
    for selectors, body in rules(css):
        names = [s.strip() for s in selectors.split(",")]
        if "body" in names and re.search(r"overflow(-[xy])?\s*:\s*(hidden|clip|auto|scroll)", body):
            return selectors.strip()
    return None


class OverlayCssTests(unittest.TestCase):
    def read(self, name):
        with open(os.path.join(ROOT, name), encoding="utf-8") as f:
            return f.read()

    def test_shared_css_does_not_clip_on_body(self):
        self.assertIsNone(body_clips(self.read("overlay.css")))

    def test_overlay_pages_do_not_clip_on_body(self):
        for name in OVERLAYS:
            for style in re.findall(r"<style>(.*?)</style>", self.read(name), flags=re.S):
                self.assertIsNone(body_clips(style), name)

    def test_html_still_hides_scrollbars(self):
        css = self.read("overlay.css")
        self.assertTrue(any(s.strip() == "html" and "overflow: hidden" in b for s, b in rules(css)))


if __name__ == "__main__":
    unittest.main()
