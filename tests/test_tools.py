"""The tools of this repository, with Biniru Music Lab's own check (MUSICLAB_STUDIO = a checkout of it).

  MUSICLAB_STUDIO=<biniru-music-lab> python -m unittest discover -s tests
"""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

import build_index  # noqa: E402
import check_look  # noqa: E402
import lookcheck  # noqa: E402
import submission  # noqa: E402

LOOKS = lookcheck.studio_looks()
BG = "vec3 background(vec2 uv) { return u_pal[0] + uv.y * u_bass; }\n"
GOOD = {"format": 1, "name": "Test Glow", "author": "Someone", "license": "MIT", "version": "1.0", "note": "A test.",
        "palettes": {"verse": ["#000000", "#222222", "#ffffff", "#ff8800"]},
        "layers": [{"type": "background", "shader": "bg.glsl"}, {"type": "typography", "style": "lines"}]}
# What GitHub makes of a filled-in form (its own layout: "### <label>" and the value)
BODY = """### Name of the look

Test Glow

### Your name (as it should appear with the look)

Someone

### Licence

MIT

### The look (.zip)

[test-glow.zip](https://github.com/user-attachments/files/18812345/test-glow.zip)

### A screenshot (optional)

_No response_

### Update of your own look

No

### The rules

- [X] I made this look myself
"""


def make_zip(path, key="test-glow", look=None, extra=None):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{key}/", "")
        z.writestr(f"{key}/look.json", json.dumps(look or GOOD))
        z.writestr(f"{key}/bg.glsl", BG)
        z.writestr(f"{key}/LICENSE.txt", "MIT License\n")
        for n, data in (extra or {}).items():
            z.writestr(f"{key}/{n}", data)
    return path


class Repo(unittest.TestCase):
    """A temporary copy of the repository layout, so nothing here touches the real looks/."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="looks-repo-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for name, value in (("ROOT", self.tmp), ("LOOKS", os.path.join(self.tmp, "looks")),
                            ("DIST", os.path.join(self.tmp, "dist")), ("INDEX", os.path.join(self.tmp, "index.json"))):
            p = mock.patch.object(lookcheck, name, value)
            p.start()
            self.addCleanup(p.stop)
        os.makedirs(lookcheck.LOOKS)

    def add_look(self, key, submitter="someone", added="2026-12-23", **look):
        folder = os.path.join(lookcheck.LOOKS, key)
        os.makedirs(folder)
        with open(os.path.join(folder, "look.json"), "w", encoding="utf-8") as f:
            json.dump(dict(GOOD, **look), f)
        with open(os.path.join(folder, "bg.glsl"), "w") as f:
            f.write(BG)
        lookcheck.write_json(os.path.join(folder, "community.json"), {"submitter": submitter, "added": added})
        with open(os.path.join(folder, "preview.webp"), "wb") as f:
            f.write(b"RIFF....WEBP")
        return folder


class FormTest(unittest.TestCase):
    def test_het_formulier_lezen(self):
        f = lookcheck.form_fields(BODY)
        self.assertEqual(f["Name of the look"], "Test Glow")
        self.assertEqual(f["Licence"], "MIT")
        self.assertEqual(f["A screenshot (optional)"], "")
        self.assertEqual(f[submission.UPDATE_FIELD], "No")
        self.assertEqual(lookcheck.zip_link(BODY),
                         "https://github.com/user-attachments/files/18812345/test-glow.zip")
        self.assertEqual(lookcheck.zip_link("no attachment here"), "")
        self.assertEqual(lookcheck.zip_link("https://evil.example/files/1/x.zip"), "")  # only GitHub's own

    def test_het_formulier_noemt_dezelfde_velden(self):
        form = open(os.path.join(os.path.dirname(HERE), ".github", "ISSUE_TEMPLATE", "look.yml"), encoding="utf-8").read()
        self.assertIn(f"label: {submission.UPDATE_FIELD}", form)
        for fid in ("id: name", "id: author", "id: license", "id: zip"):  # the studio fills these in through the link
            self.assertIn(fid, form)
        for lic in LOOKS.LICENSES:  # exactly the studio's names: it fills the dropdown in through the link
            self.assertIn(f"- {lic}", form)


class CheckTest(Repo):
    def test_een_goede_zip(self):
        look, folder = lookcheck.check_zip(LOOKS, make_zip(os.path.join(self.tmp, "a.zip")))
        self.addCleanup(shutil.rmtree, os.path.dirname(folder), True)
        self.assertEqual((look["key"], look["name"]), ("test-glow", "Test Glow"))
        self.assertEqual(sorted(os.listdir(folder)), ["bg.glsl", "license.txt", "look.json"])

    def test_wat_de_studio_weigert_weigert_de_repo_ook(self):
        with self.assertRaises(LOOKS.LookError) as e:
            lookcheck.check_zip(LOOKS, make_zip(os.path.join(self.tmp, "b.zip"), extra={"hack.js": "alert(1)"}))
        self.assertIn("a look holds only", str(e.exception))
        with self.assertRaises(LOOKS.LookError) as e:
            lookcheck.check_zip(LOOKS, make_zip(os.path.join(self.tmp, "c.zip"), key="neon-grid"))
        self.assertIn("studio has a look", str(e.exception))
        with self.assertRaises(LOOKS.LookError):
            lookcheck.check_zip(LOOKS, make_zip(os.path.join(self.tmp, "d.zip"), look=dict(GOOD, license="All rights reserved")))

    def test_een_naam_die_al_bestaat_alleen_als_update_van_dezelfde_maker(self):
        self.add_look("test-glow", submitter="Someone")
        path = make_zip(os.path.join(self.tmp, "e.zip"))
        with self.assertRaises(LOOKS.LookError) as e:
            submission.judge(LOOKS, path, {submission.UPDATE_FIELD: "No"}, "someone")
        self.assertIn('community look in the folder "test-glow"', str(e.exception))
        self.assertIn('"Test Glow Dusk" and test-glow-dusk', str(e.exception))  # a free name to use
        with self.assertRaises(LOOKS.LookError):  # someone else may not take it over
            submission.judge(LOOKS, path, {submission.UPDATE_FIELD: "test-glow"}, "other-user")
        look, folder = submission.judge(LOOKS, path, {submission.UPDATE_FIELD: "test-glow"}, "someone")
        self.addCleanup(shutil.rmtree, os.path.dirname(folder), True)
        self.assertEqual(look["key"], "test-glow")

    def test_dezelfde_naam_in_een_andere_map(self):
        """23 Dec: a name that is taken. The name people see counts too, compared as the studio compares names,
        and the answer suggests a name that is free (a word added, not a "2")."""
        self.add_look("test-glow")
        self.add_look("test-glow-dusk", name="Test Glow Dusk")  # the first suggestion is taken: the next one
        path = make_zip(os.path.join(self.tmp, "f.zip"), key="my-glow", look=dict(GOOD, name="TEST glow"))
        with self.assertRaises(LOOKS.LookError) as e:
            submission.judge(LOOKS, path, {submission.UPDATE_FIELD: "No"}, "someone")
        msg = str(e.exception)
        self.assertIn('community look named "TEST glow" already (folder test-glow)', msg)
        self.assertIn('"TEST glow Bloom" and test-glow-bloom', msg)
        free = make_zip(os.path.join(self.tmp, "g.zip"), key="test-glow-bloom", look=dict(GOOD, name="TEST glow Bloom"))
        look, folder = submission.judge(LOOKS, free, {submission.UPDATE_FIELD: "No"}, "someone")  # and it is free
        self.addCleanup(shutil.rmtree, os.path.dirname(folder), True)
        self.assertEqual(look["key"], "test-glow-bloom")

    def test_een_update_mag_zijn_eigen_naam_houden_maar_geen_andere_nemen(self):
        self.add_look("test-glow", submitter="someone")
        self.add_look("other-look", name="Other Look")
        mine = make_zip(os.path.join(self.tmp, "h.zip"), look=dict(GOOD, version="1.1"))
        look, folder = submission.judge(LOOKS, mine, {submission.UPDATE_FIELD: "test-glow"}, "someone")
        self.addCleanup(shutil.rmtree, os.path.dirname(folder), True)
        taking = make_zip(os.path.join(self.tmp, "i.zip"), look=dict(GOOD, name="Other Look", version="1.2"))
        with self.assertRaises(LOOKS.LookError):
            submission.judge(LOOKS, taking, {submission.UPDATE_FIELD: "test-glow"}, "someone")

    def test_een_pull_request_met_een_naam_die_al_bestaat(self):
        self.add_look("test-glow")
        copy = self.add_look("glow-copy", name="Test Glow")
        own = self.add_look("neon-grid", name="Fine Name")  # a folder of the studio's own looks
        plain = self.add_look("plain-copy", name="Plain")  # a name of the studio's own looks
        unique = self.add_look("unique-one", name="Unique One")  # on main already: its own name is no clash
        argv = ["check_look.py", copy, own, plain, unique]
        with mock.patch("sys.stdout", new=io.StringIO()) as out, mock.patch.object(sys, "argv", argv):
            self.assertEqual(check_look.main(), 1)
        lines = out.getvalue().splitlines()
        self.assertTrue(lines[0].startswith("NO") and "community look named" in lines[0], lines[0])
        self.assertTrue(lines[1].startswith("NO") and "studio has a look" in lines[1], lines[1])
        self.assertTrue(lines[2].startswith("NO") and "belongs to a look of the studio" in lines[2], lines[2])
        self.assertTrue(lines[3].startswith("OK"), lines[3])

    def test_alleen_gewone_bestanden_in_een_lookmap(self):
        """Review 23 Dec, M2: publish zette elk bestand van een map in de zip, ook ongekeurde en links (een readme.md als
        link naar ../../.git/config publiceerde de token van de job). Nu weigert de keuring ze, en de zip neemt ze nooit."""
        folder = self.add_look("odd-files")
        with open(os.path.join(folder, "notes.exe"), "wb") as f:
            f.write(b"MZ")
        with self.assertRaises(LOOKS.LookError) as e:
            lookcheck.check_folder(LOOKS, folder)
        self.assertIn("notes.exe", str(e.exception))
        os.remove(os.path.join(folder, "notes.exe"))
        os.makedirs(os.path.join(folder, "sub"))
        with self.assertRaises(LOOKS.LookError):
            lookcheck.check_folder(LOOKS, folder)
        os.rmdir(os.path.join(folder, "sub"))
        with open(os.path.join(folder, "LICENSE.txt"), "w") as f:  # as the real looks have it: upper case is fine
            f.write("MIT License\n")
        self.assertEqual(lookcheck.check_folder(LOOKS, folder)["key"], "odd-files")
        secret = os.path.join(self.tmp, "secret.txt")
        with open(secret, "w") as f:
            f.write("token")
        try:
            os.symlink(secret, os.path.join(folder, "readme.md"))
        except OSError:
            self.skipTest("no rights to make a link on this PC")  # Windows without developer mode
        self.assertNotIn("readme.md", lookcheck.look_files(folder))
        with self.assertRaises(LOOKS.LookError):
            lookcheck.check_folder(LOOKS, folder)

    def test_namen_in_de_woorden_van_de_bot(self):
        """Review L2: wat een inzender schrijft, staat in het commentaar van de bot als code, nooit als markdown."""
        self.assertEqual(submission.code("[x](https://evil.example) @someone `y`"),
                         "`[x](https://evil.example) @someone 'y'`")

    def test_te_grote_download(self):
        class Big:
            def __init__(self, *a, **k): pass
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self, n): return b"x" * n
        with self.assertRaises(ValueError):
            submission.download("https://github.com/user-attachments/files/1/x.zip", os.path.join(self.tmp, "x.zip"),
                                opener=lambda *a, **k: Big())


class IndexTest(Repo):
    def test_index_en_zips(self):
        self.add_look("older-one", name="Older", added="2026-12-01")
        self.add_look("b-look", name="Bee", added="2026-12-23")
        self.add_look("a-look", name="Aye", added="2026-12-23")
        index = build_index.build()
        self.assertEqual([e["key"] for e in index["looks"]], ["a-look", "b-look", "older-one"])
        e = index["looks"][0]
        zp = os.path.join(self.tmp, e["zip"])
        self.assertEqual((e["sha256"], e["size"]), (lookcheck.sha256(zp), os.path.getsize(zp)))
        self.assertEqual(e["preview"], "looks/a-look/preview.webp")
        with zipfile.ZipFile(zp) as z:  # the preview and community.json stay out of the zip
            self.assertEqual(sorted(z.namelist()), ["a-look/bg.glsl", "a-look/look.json"])
            # the same bytes on every PC: Python marks a zip made on Windows with 0, on GitHub's machines with 3
            self.assertEqual({i.create_system for i in z.infolist()}, {3})
        first = lookcheck.sha256(zp)
        build_index.build()
        self.assertEqual(lookcheck.sha256(zp), first)  # always the same bytes
        lib = tempfile.mkdtemp(prefix="studio-lib-")
        self.addCleanup(shutil.rmtree, lib, True)
        self.assertEqual(LOOKS.import_zip(zp, lib)["key"], "a-look")  # and the studio takes it as it is

    def test_een_slechte_look_stopt_de_lijst_en_een_weggehaalde_verdwijnt(self):
        self.add_look("good-one")
        build_index.build()
        shutil.rmtree(os.path.join(lookcheck.LOOKS, "good-one"))
        self.assertEqual(build_index.build()["looks"], [])
        self.assertFalse(os.path.exists(os.path.join(lookcheck.DIST, "good-one.zip")))
        folder = self.add_look("bad-one")
        os.remove(os.path.join(folder, "bg.glsl"))
        with self.assertRaises(LOOKS.LookError):
            build_index.build()


if __name__ == "__main__":
    unittest.main()
