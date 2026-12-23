"""A look sent in with the form (an issue): fetch its zip, check it as Biniru Music Lab does, and answer.

  python tools/submission.py --issue 12 --submitter octocat --studio studio        (in .github/workflows/check.yml)

Good: a branch with looks/<key>/ and community.json, and a pull request that a person accepts by merging it. Not good:
a comment on the issue that says what to change, in the studio's own words. Everything about the issue is read
through the GitHub API (gh), never through the shell: what someone types in a form is data, not a command.
"""
import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request

import lookcheck

MAX_DOWNLOAD = 2 * 1024 * 1024  # a look zip is a few KB; the studio takes at most 1 MB unpacked
UPDATE_FIELD = "Update of your own look"  # the form's dropdown: "No" or the look's folder name


def gh(*args: str, data: str = "") -> str:
    out = subprocess.run(["gh", *args], input=data or None, capture_output=True, text=True, encoding="utf-8",
                         check=True)
    return out.stdout


def code(text: str) -> str:
    """A name from a submission in the bot's own words: as code, so it is shown, never read as markdown (review L2)."""
    return "`" + str(text).replace("`", "'").replace("\n", " ") + "`"


def label(issue: int, *args: str) -> None:
    """Labels are a help, not a must: a label that is not there (yet) is no reason to stop."""
    subprocess.run(["gh", "issue", "edit", str(issue), *args], capture_output=True, text=True)


def git(*args: str) -> None:
    subprocess.run(["git", *args], check=True)


def download(url: str, dest: str, opener=urllib.request.urlopen) -> str:
    with opener(urllib.request.Request(url, headers={"User-Agent": "biniru-music-lab-looks"}), timeout=60) as r:
        data = r.read(MAX_DOWNLOAD + 1)
    if len(data) > MAX_DOWNLOAD:
        raise ValueError("The zip is larger than 2 MB: a look is a few small text files.")
    with open(dest, "wb") as f:
        f.write(data)
    return dest


def may_update(fields: dict, submitter: str) -> str:
    """The key this submission may replace: only a look the same GitHub user sent in before."""
    key = (fields.get(UPDATE_FIELD) or "").strip().lower()
    if not key or key == "no":
        return ""
    about = lookcheck.read_json(os.path.join(lookcheck.LOOKS, key, lookcheck.COMMUNITY), {}) or {}
    return key if about.get("submitter", "").lower() == submitter.lower() else ""


def judge(looks, zip_path: str, fields: dict, submitter: str) -> tuple:
    """(look, folder) or raises LookError: the check of the studio, plus the community's own name rule."""
    return lookcheck.check_zip(looks, zip_path, lookcheck.community_keys(), may_replace=may_update(fields, submitter))


def accept(look: dict, folder: str, issue: int, submitter: str) -> str:
    """looks/<key>/ in a new branch, pushed, and a pull request. Returns its link."""
    key = look["key"]
    target = os.path.join(lookcheck.LOOKS, key)
    branch = f"look/{key}-{issue}"
    git("checkout", "-b", branch)
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(folder, target)
    about = lookcheck.read_json(os.path.join(target, lookcheck.COMMUNITY), {}) or {}
    lookcheck.write_json(os.path.join(target, lookcheck.COMMUNITY), {
        "submitter": submitter, "added": about.get("added") or dt.date.today().isoformat(), "issue": issue})
    git("add", target)
    git("-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
        "commit", "-m", f"Look: {look['name']} ({key}) from #{issue}")
    git("push", "origin", branch)
    body = (f"From #{issue} by @{submitter}. Biniru Music Lab's own check passed: {code(look['name'])} by {code(look['author'])}, "
            f"{look['license']}, version {look['version']}.\n\nBefore merging: look at the preview, the name (no brands "
            "or real people), and whether the code looks copied. Merging publishes it.\n\nCloses #" + str(issue))
    return gh("pr", "create", "--head", branch, "--title", f"Look: {look['name']}", "--body", body,
              "--label", "needs review").strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--issue", type=int, required=True)
    ap.add_argument("--submitter", required=True)
    ap.add_argument("--studio", default="studio")
    a = ap.parse_args()
    repo = os.environ["GITHUB_REPOSITORY"]
    issue = json.loads(gh("api", f"repos/{repo}/issues/{a.issue}"))
    fields = lookcheck.form_fields(issue.get("body") or "")
    link = lookcheck.zip_link(issue.get("body") or "")
    say = lambda text: gh("issue", "comment", str(a.issue), "--body-file", "-", data=text)  # noqa: E731
    if not link:
        say("I could not find a zip in the form. Drag the look's .zip into the field **The look (.zip)** "
            "(edit the issue), and I will check it again.")
        return 0
    looks = lookcheck.studio_looks(a.studio)
    tmp = tempfile.mkdtemp(prefix="submission-")
    try:
        zip_path = download(link, os.path.join(tmp, "look.zip"))
        look, folder = judge(looks, zip_path, fields, a.submitter)
    except (looks.LookError, ValueError, OSError) as e:
        label(a.issue, "--add-label", "needs changes")
        # review 23 Dec, L2: the message can hold file names from the zip; in a code block they stay plain text (no
        # links, no @mentions in the bot's voice)
        msg = str(e).replace("`", "'")
        say(f"Biniru Music Lab would not add this look:\n\n```text\n{msg}\n```\n\nMade with AI? Paste this message "
            "into the assistant, ask for a new zip, then edit the issue and drag the new zip in. I check it again.")
        shutil.rmtree(tmp, ignore_errors=True)
        return 0
    try:
        pr = accept(look, folder, a.issue, a.submitter)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(os.path.dirname(folder), ignore_errors=True)
    label(a.issue, "--remove-label", "needs changes")
    label(a.issue, "--add-label", "checked")
    say(f"Thank you! The look passed the studio's check: {code(look['name'])}. It is waiting for a person to look at it: "
        f"{pr}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
