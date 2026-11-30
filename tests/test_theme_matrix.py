import json, os, shutil, subprocess, sys, tempfile, unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path

HERE = Path(__file__).resolve().parent
BIN = HERE.parent / "bin" / "theme-matrix"
FIX = HERE / "fixtures"
tm = SourceFileLoader("tm", str(BIN)).load_module()

def img(w, h, fill=(0, 0, 0)):
    return {"w": w, "h": h, "px": bytearray(bytes(fill) * (w * h))}

def paint(im, x0, x1, y0, y1, c):
    for y in range(y0, y1):
        for x in range(x0, x1):
            i = (y * im["w"] + x) * 3; im["px"][i:i+3] = bytes(c)

class Color(unittest.TestCase):
    def test_wcag_extremes(self):
        self.assertAlmostEqual(tm.contrast((0, 0, 0), (255, 255, 255)), 21.0, places=1)
        self.assertAlmostEqual(tm.contrast((10, 10, 10), (10, 10, 10)), 1.0)
    def test_known_pair(self):  # #777 on white is the classic 4.48:1
        self.assertAlmostEqual(tm.contrast(tm.hex2rgb("#777777"), (255, 255, 255)), 4.48, places=2)
    def test_grade(self):
        self.assertEqual(tm.grade(2.9, 4.5), "fail"); self.assertEqual(tm.grade(4.0, 4.5), "warn"); self.assertEqual(tm.grade(7, 4.5), "ok")

class Themes(unittest.TestCase):
    def test_toml_comments_and_hex(self):
        d = tm.toml_flat('a = "#123456"  # note\n[bar]\ntext = accent\nn = 1.0\n')
        self.assertEqual(d, {"a": "#123456", "bar.text": "accent", "bar.n": "1.0"})
    def test_palette_dark(self):
        p = tm.palette(FIX / "themes" / "night-owl")
        self.assertEqual(p["mode"], "dark"); self.assertEqual(p["colors"]["urgent"], "#ef5350")
        self.assertEqual(p["colors"]["bar.background"], "#011627")
    def test_palette_fallbacks_and_shell_roles(self):
        p = tm.palette(FIX / "themes" / "paper")
        self.assertEqual(p["mode"], "light")                     # from luminance
        self.assertEqual(p["colors"]["urgent"], "#c53030")        # color1
        self.assertEqual(p["colors"]["muted"], "#999999")         # color8
        self.assertEqual(p["colors"]["bar.background"], "#eeeeee")
        self.assertEqual(p["colors"]["bar.text"], "#2b6cb0")      # role name resolved

class Lint(unittest.TestCase):
    def run_cli(self, *args):
        env = dict(os.environ, OMARCHY_PATH="/nonexistent", XDG_CONFIG_HOME="/nonexistent")
        env.pop("GITHUB_STEP_SUMMARY", None)
        return subprocess.run([sys.executable, str(BIN), *args], capture_output=True, text=True, env=env)
    def test_roles_found(self):
        roles, inherited, hexes = tm.plugin_colors(FIX / "plugin-hardcoded")
        self.assertEqual(roles, ["muted"]); self.assertEqual(hexes, ["#777777"]); self.assertEqual(inherited, [])
        roles, inherited, hexes = tm.plugin_colors(FIX / "plugin-good")
        self.assertEqual(roles, []); self.assertEqual(inherited, ["bar.active", "bar.text"])
    def test_inherited_never_fails(self):
        r = self.run_cli("lint", str(FIX / "plugin-good"), "--themes-dir", str(FIX / "themes"))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
    def test_own_colors_fail(self):
        r = self.run_cli("lint", str(FIX / "plugin-hardcoded"), "--themes-dir", str(FIX / "themes"))
        self.assertEqual(r.returncode, 1); self.assertIn("night-owl", r.stdout); self.assertIn("hardcoded", r.stdout)
    def test_json(self):
        r = self.run_cli("lint", str(FIX / "plugin-hardcoded"), "--themes-dir", str(FIX / "themes"), "--json")
        rows = json.loads(r.stdout); self.assertEqual({x["theme"] for x in rows}, {"night-owl", "paper"})
    def test_step_summary(self):
        with tempfile.NamedTemporaryFile("r", suffix=".md") as f:
            env = dict(os.environ, GITHUB_STEP_SUMMARY=f.name, OMARCHY_PATH="/x", XDG_CONFIG_HOME="/x")
            subprocess.run([sys.executable, str(BIN), "lint", str(FIX / "plugin-good"), "--themes-dir", str(FIX / "themes")], env=env, capture_output=True)
            self.assertIn("Theme Matrix contrast", open(f.name).read())

class Pixels(unittest.TestCase):
    def test_ppm(self):
        data = b"P6\n# c\n2 1\n255\n" + bytes([1, 2, 3, 4, 5, 6])
        p = tm.parse_ppm(data); self.assertEqual((p["w"], p["h"]), (2, 1)); self.assertEqual(bytes(p["px"]), bytes([1, 2, 3, 4, 5, 6]))
    def test_blank(self):
        self.assertTrue(tm.blank(img(5, 2))); im = img(5, 2); paint(im, 1, 2, 0, 1, (9, 9, 9)); self.assertFalse(tm.blank(im))
    def test_diff_finds_widget_and_ignores_clock_and_flicker(self):
        before = img(200, 10, (20, 20, 30)); after = img(200, 10, (20, 20, 30)); noise = img(200, 10, (20, 20, 30))
        paint(after, 90, 110, 2, 8, (200, 200, 200))     # clock minute changed (center)
        paint(after, 130, 160, 2, 8, (220, 220, 220))    # the new widget
        paint(after, 185, 195, 2, 8, (90, 90, 90))       # flickering icon...
        paint(noise, 185, 195, 2, 8, (90, 90, 90))       # ...also changed between the two "before" shots
        self.assertEqual(tm.diff_span(before, after, False, noise=noise), (130, 159))
    def test_diff_vertical(self):
        before = img(10, 300); after = img(10, 300); paint(after, 2, 8, 200, 240, (255, 255, 255))
        self.assertEqual(tm.diff_span(before, after, True), (200, 239))
    def test_diff_vertical_letters_stay_one_widget(self):
        before = img(10, 300); after = img(10, 300)
        for y in (180, 200, 220, 240): paint(after, 2, 8, y, y + 9, (255, 255, 255))   # T A M U, 11px apart
        self.assertEqual(tm.diff_span(before, after, True), (180, 248))
    def test_tail_matches(self):
        before = img(200, 10); paint(before, 180, 190, 2, 8, (200, 200, 200))   # icons
        drawing = img(200, 10); paint(drawing, 130, 160, 2, 8, (255, 255, 255))  # widget drawn, icons not yet
        done = img(200, 10); paint(done, 130, 160, 2, 8, (255, 255, 255)); paint(done, 180, 190, 2, 8, (200, 200, 200))
        self.assertFalse(tm.tail_matches(before, drawing, 159, False))
        self.assertTrue(tm.tail_matches(before, done, 159, False))
    def test_diff_nothing(self):
        self.assertIsNone(tm.diff_span(img(50, 5), img(50, 5), False))
    def test_measure(self):
        im = img(40, 10, (255, 255, 255)); paint(im, 10, 20, 3, 7, (0, 0, 0))
        m = tm.measure(im, (0, 39), False); self.assertTrue(m["visible"]); self.assertAlmostEqual(m["ratio"], 21.0, places=0)
        self.assertFalse(tm.measure(img(40, 10), (0, 39), False)["visible"])

@unittest.skipUnless(shutil.which("magick"), "needs ImageMagick")
class Outputs(unittest.TestCase):
    def test_report_and_readme(self):
        d = Path(tempfile.mkdtemp()); (d / "shots").mkdir()
        subprocess.run(["magick", "-size", "60x26", "xc:#1a1b26", str(d / "shots" / "a-top.png")], check=True)
        meta = {"plugin": "t", "name": "T", "version": "1", "tool": tm.VERSION, "date": "x", "omarchy": "4", "minContrast": 4.5, "positions": ["top"], "seconds": 1}
        shots = [{"theme": "A", "slug": "a", "mode": "dark", "position": "top", "file": "shots/a-top.png", "ratio": 2.0, "visible": True, "grade": "fail"}]
        (d / "matrix.json").write_text(json.dumps({"meta": meta, "shots": shots, "lint": []}))
        tm.build_outputs(d); self.assertTrue((d / "grid-top.png").exists()); self.assertIn("2.0:1 ❌", (d / "report.md").read_text())
        readme = d / "README.md"; readme.write_text("# T\n")
        class A: pass
        a = A(); a.out_dir = str(d); a.readme = str(readme); tm.cmd_readme(a); tm.cmd_readme(a)
        self.assertEqual(readme.read_text().count(tm.GRID_MARK[0]), 1)

if __name__ == "__main__":
    unittest.main()
