"""The gallery picture of every look: drawn by Biniru Music Lab itself, on a real graphics card (GitHub's machines have
none). Run on your own PC when you accept a look; it writes looks/<key>/preview.webp.

  py -3.13 tools/preview.py <studio-python> <biniru-music-lab> <a song folder> [key ...]

The song folder holds audio.flac, meta.json and a timing (words.json or one *.words.json), like a song of the studio's
library. A studio starts on port 7871 with a temporary library (that one song) and this repository's looks/ as its
extra looks folder (MUSICLAB_LOOKS), and no music model (nothing is loaded). Edge (headless, Playwright) opens the
song's lyric video, picks each look, goes to a moment with a word being sung and takes the picture of the video. ffmpeg
turns it into webp.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOOKS = os.path.join(HERE, "looks")
PORT = 7871
AT = 16.0  # seconds into the song: a line is on screen, a word is being sung


def song_library(src: str, lib: str) -> str:
    eid = "20261223-000000-01"
    d = os.path.join(lib, eid)
    os.makedirs(d)
    shutil.copy2(os.path.join(src, "audio.flac"), os.path.join(d, "audio.flac"))
    meta = json.load(open(os.path.join(src, "meta.json"), encoding="utf-8"))
    wf = os.path.join(src, "words.json")
    if not os.path.isfile(wf):
        wf = sorted(glob.glob(os.path.join(src, "*.words.json")))[0]
    words = json.load(open(wf, encoding="utf-8"))
    dur = float(meta.get("duration") or words.get("duration") or 60.0)
    doc = {"v": 1, "how": "after", "model": "standard", "language": "en", "duration": dur,
           "made": "2026-12-23T09:00:00", "seconds": 10.0, "lines": words["lines"]}
    for f in ("words.json", "words.auto.json"):
        json.dump(doc, open(os.path.join(d, f), "w", encoding="utf-8"))
    meta.update({"id": eid, "title": "Preview", "duration": dur, "created": "2026-12-23T09:00:00",
                 "peaks": meta.get("peaks") or [0.5] * 600,
                 "lyric_timing": {"v": 1, "how": "after", "made": "2026-12-23T09:00:00", "lines": len(doc["lines"]),
                                  "words": sum(len(ln["words"]) for ln in doc["lines"])}})
    meta.pop("project", None)
    meta["lyrics"] = meta.get("lyrics") or "\n".join(ln["text"] for ln in doc["lines"])
    json.dump(meta, open(os.path.join(d, "meta.json"), "w", encoding="utf-8"))
    return eid


def main() -> int:
    py, studio, src = sys.argv[1:4]
    keys = sys.argv[4:] or sorted(k for k in os.listdir(LOOKS) if os.path.isdir(os.path.join(LOOKS, k)))
    tmp = tempfile.mkdtemp(prefix="look-preview-")
    lib = os.path.join(tmp, "library")
    song_library(src, lib)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("MUSICLAB_", "ACE_STUDIO_"))}
    env.update(MUSICLAB_LIBRARY=lib, MUSICLAB_MODELS=os.path.join(tmp, "models"), MUSICLAB_PORT=str(PORT),
               MUSICLAB_LOOKS=LOOKS, MUSICLAB_ACE_ROOT=os.environ.get("MUSICLAB_ACE_ROOT", ""),
               MUSICLAB_YUE_HOME=os.path.join(tmp, "no-yue"), MUSICLAB_FLASH_HOME=os.path.join(tmp, "no-flash"),
               PYTHONIOENCODING="utf-8")
    log = open(os.path.join(tmp, "server.log"), "w", encoding="utf-8")
    srv = subprocess.Popen([py, "-m", "app.server"], cwd=studio, env=env, stdout=log, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{PORT}"
    made = []
    try:
        for _ in range(180):
            try:
                if json.load(urllib.request.urlopen(base + "/api/status")).get("ready"):
                    break
            except OSError:
                pass
            time.sleep(1)
        with sync_playwright() as p:
            b = p.chromium.launch(channel="msedge", headless=True,
                                  args=["--enable-gpu", "--ignore-gpu-blocklist", "--use-angle=d3d11"])
            page = b.new_page(viewport={"width": 1920, "height": 1080})
            page.goto(base + "/")
            page.wait_for_selector(".card", state="attached", timeout=30000)
            time.sleep(1.5)
            if not page.locator(".card").first.is_visible():
                page.locator("#models-panel").get_by_role("button", name="Close").first.click()
            page.locator(".card", has_text="Preview").first.locator('[data-act="more"]').click()
            page.get_by_text("Make a lyric video…", exact=True).click()
            page.wait_for_selector("#lv-view .lv-look", timeout=30000)
            time.sleep(1.5)
            for key in keys:
                name = json.load(open(os.path.join(LOOKS, key, "look.json"), encoding="utf-8"))["name"]
                page.locator("#lv-view .lv-look", has_text=name).first.click()
                time.sleep(1.0)
                page.evaluate(f"window.lyricEditorSeek({AT})")
                time.sleep(2.5)  # the look settles: its palette, the camera, the particles
                png = os.path.join(tmp, f"{key}.png")
                page.locator("#lv-view .lv-canvas").screenshot(path=png)
                out = os.path.join(LOOKS, key, "preview.webp")
                subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", png, "-vf",
                                "scale=960:-2", "-quality", "82", out], check=True)
                made.append((key, os.path.getsize(out)))
                print(f"{key}: {out} ({os.path.getsize(out) // 1024} KB)", flush=True)
            b.close()
    finally:
        srv.terminate()
        shutil.rmtree(tmp, ignore_errors=True)
    return 0 if len(made) == len(keys) else 1


if __name__ == "__main__":
    sys.exit(main())
