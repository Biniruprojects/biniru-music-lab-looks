"""Build dist/<key>.zip for every look in looks/ and index.json, the list Biniru Music Lab and the website read.

  python tools/build_index.py --studio <biniru-music-lab>

Run by .github/workflows/publish.yml after a look is accepted (merged into main). Every look is checked again first: a
look the studio would refuse never reaches the list. The zips always come out the same, so the sha256 in the list is
what the studio checks before it installs one.
"""
import argparse
import os
import sys

import lookcheck

FORMAT = 1


def build(studio: str = "") -> dict:
    looks = lookcheck.studio_looks(studio)
    entries = []
    for key in sorted(lookcheck.community_keys()):
        folder = os.path.join(lookcheck.LOOKS, key)
        look = lookcheck.check_folder(looks, folder)  # LookError stops the build: fix the look first
        dest = lookcheck.build_zip(folder, os.path.join(lookcheck.DIST, f"{key}.zip"))
        about = lookcheck.read_json(os.path.join(folder, lookcheck.COMMUNITY), {}) or {}
        preview = next((p for p in lookcheck.PREVIEWS if os.path.isfile(os.path.join(folder, p))), "")
        entries.append({
            "key": key, "name": look["name"], "author": look["author"], "license": look["license"],
            "version": look["version"], "note": look.get("note") or "",
            "zip": f"dist/{key}.zip", "sha256": lookcheck.sha256(dest), "size": os.path.getsize(dest),
            "preview": f"looks/{key}/{preview}" if preview else "",
            "submitter": about.get("submitter", ""), "added": about.get("added", ""),
        })
    for old in os.listdir(lookcheck.DIST) if os.path.isdir(lookcheck.DIST) else []:  # a removed look leaves dist/ too
        if old.endswith(".zip") and old[:-4] not in {e["key"] for e in entries}:
            os.remove(os.path.join(lookcheck.DIST, old))
    entries.sort(key=lambda e: e["name"].lower())  # A to Z within a day,
    entries.sort(key=lambda e: e["added"] or "", reverse=True)  # newest day first (sort is stable)
    index = {"format": FORMAT, "looks": entries}
    lookcheck.write_json(lookcheck.INDEX, index)
    return index


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--studio", default="")
    index = build(ap.parse_args().studio)
    print(f"index.json: {len(index['looks'])} looks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
