"""Check looks the way Biniru Music Lab does.

  python tools/check_look.py --studio <biniru-music-lab> looks/my-look [looks/other ...]   folders in this repository
  python tools/check_look.py --studio <biniru-music-lab> my-look.zip                      a zip someone sent

Prints what is wrong in the studio's own words; exit code 1 when a look is refused. Used by .github/workflows/check.yml
for pull requests (it runs this file from the main branch, never from the pull request itself).
"""
import argparse
import os
import shutil
import sys

import lookcheck


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--studio", default="")
    a = ap.parse_args()
    looks = lookcheck.studio_looks(a.studio)
    bad = 0
    for path in a.paths:
        try:
            if path.lower().endswith(".zip"):
                look, folder = lookcheck.check_zip(looks, path, lookcheck.community_keys())
                shutil.rmtree(folder, ignore_errors=True)
            else:
                look = lookcheck.check_folder(looks, path)
                key = os.path.basename(os.path.normpath(path))  # the same folder on main = an update of that look
                clash = lookcheck.name_clash(looks, key, look["name"], lookcheck.community_keys(), may_replace=key,
                                             form=False)
                if clash:
                    raise looks.LookError(clash)
            print(f"OK   {path}: “{look['name']}” by {look['author']}, {look['license']}, version {look['version']}")
        except looks.LookError as e:
            bad += 1
            print(f"NO   {path}: {e}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
