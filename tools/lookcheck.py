"""What every tool here shares: the look check of Biniru Music Lab itself (its app/looks.py), never a copy of it, and
zips that come out the same, byte for byte, every time they are built.

The studio is a checkout of github.com/Biniruprojects/biniru-music-lab (the Actions clone it at a fixed tag; on your
own PC: --studio or MUSICLAB_STUDIO). Its app/looks.py uses only Python's standard library and runs no shader: it reads
look.json and the GLSL text and refuses what the studio would refuse.
"""
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile

ZIP_DATE = (1980, 1, 1, 0, 0, 0)  # the same bytes for the same files: the sha256 in index.json stays true
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOOKS = os.path.join(ROOT, "looks")
DIST = os.path.join(ROOT, "dist")
INDEX = os.path.join(ROOT, "index.json")
PREVIEWS = ("preview.webp", "preview.png", "preview.jpg")
COMMUNITY = "community.json"  # who sent it in and when; written when it is accepted


def studio_looks(studio: str = ""):
    """app.looks of Biniru Music Lab."""
    studio = os.path.abspath(studio or os.environ.get("MUSICLAB_STUDIO") or "studio")
    if not os.path.isfile(os.path.join(studio, "app", "looks.py")):
        raise SystemExit(f"Biniru Music Lab is not at {studio} (give --studio or MUSICLAB_STUDIO).")
    if studio not in sys.path:
        sys.path.insert(0, studio)
    from app import looks  # noqa: E402
    return looks


def community_keys() -> set:
    return {k for k in os.listdir(LOOKS) if os.path.isdir(os.path.join(LOOKS, k))} if os.path.isdir(LOOKS) else set()


def look_files(folder: str) -> list:
    """The files of a look that go into its zip: look.json, its shaders, a licence or readme. Never the preview, never
    a link (review 23 Dec, M2: a readme.md that links to ../../.git/config would publish the job's token)."""
    return sorted(f for f in os.listdir(folder) if f not in PREVIEWS and f != COMMUNITY
                  and os.path.isfile(os.path.join(folder, f)) and not os.path.islink(os.path.join(folder, f)))


def plain_files(looks, folder: str) -> None:
    """A look folder holds only plain files with the names the studio takes (plus the preview and community.json):
    no links, no folders, nothing else. LookError says which one is not."""
    for f in sorted(os.listdir(folder)):
        p = os.path.join(folder, f)
        if os.path.islink(p) or not os.path.isfile(p):
            raise looks.LookError(f'"{f}" is a link or a folder: a look holds only plain files.')
        if f not in PREVIEWS and f != COMMUNITY and not looks.ZIP_NAME_RE.match(f.lower()):  # the studio: lower case
            raise looks.LookError(f'"{f}" may not be in a look: only look.json, .glsl files and a licence or readme.')


SUGGEST = ("Dusk", "Bloom", "Drift", "Glow", "Echo", "Haze", "Tide", "Nova")  # a word added: another look, not a "2"
MAX_NAME = 40  # the studio and the list show at most this much of a name


def community_names(looks, keys: set) -> dict:
    """{name as the studio compares names: key} of these community looks."""
    out = {}
    for key in keys:
        name = (read_json(os.path.join(LOOKS, key, "look.json"), {}) or {}).get("name")
        if isinstance(name, str):
            out[looks._same(name)] = key
    return out


def free_name(looks, name: str, keys: set, names: set) -> tuple:
    """(name, folder) still free everywhere, to suggest when a name is taken: the name with one word added.
    ("", "") when none of the words fits."""
    studio = looks.studio_names()
    for word in SUGGEST:
        new = f"{name[:MAX_NAME - len(word) - 1].rstrip()} {word}"
        key = looks._slug(new)
        if (looks.KEY_RE.match(key) and key not in keys and not os.path.isdir(os.path.join(looks.BUILT_IN, key))
                and looks._same(new) not in names and looks._same(new) not in studio):
            return new, key
    return "", ""


def name_clash(looks, key: str, name: str, taken: set, may_replace: str = "", form: bool = True) -> str:
    """What is wrong when another community look has this folder or this name ("" = both free). Names are compared
    as the studio compares them: "Paper Dahlia" and " PAPER dahlia" are the same. may_replace = the look this one may
    update (its own folder and name do not count). The studio's own looks are refused by the studio's check itself."""
    keys = set(taken) - {may_replace}
    names = community_names(looks, keys)
    if key in keys:
        what = f'There is a community look in the folder "{key}" already'
    elif looks._same(name) in names:
        what = f'There is a community look named "{name}" already (folder {names[looks._same(name)]})'
    else:
        return ""
    new, new_key = free_name(looks, name, keys | {key}, set(names))
    how = "change \"name\" in look.json and the folder's name"
    if new:
        how += f' (for example to "{new}" and {new_key}, or a name you like better)'
    update = ('Is it a new version of your own look? Then write its folder name in the form\'s field "Update of your '
              'own look".' if form else "Is it a new version of a look here? Then change that look's own folder.")
    return f"{what}. Give your look a name of its own: {how}. {update}"


def check_zip(looks, path: str, taken: set = frozenset(), may_replace: str = "") -> tuple:
    """(look, folder with its files) for a submitted zip: unpacked and checked exactly as "Add a look…" in the studio
    does it, plus: its folder and its name are not taken by another community look (may_replace = the key this
    submission may update). LookError says what is wrong, in the studio's own words, with a free name to use. The
    folder is a temporary copy: remove it when done."""
    lib = tempfile.mkdtemp(prefix="look-check-")
    try:
        look = looks.import_zip(path, lib)
        key = look["key"]
        clash = name_clash(looks, key, look["name"], taken, may_replace)
        if clash:
            raise looks.LookError(clash)
        out = tempfile.mkdtemp(prefix="look-")
        folder = os.path.join(out, key)
        shutil.copytree(os.path.join(looks.own_folder(lib), key), folder)
        return look, folder
    finally:
        shutil.rmtree(lib, ignore_errors=True)


def check_folder(looks, folder: str) -> dict:
    """A look folder in this repository, checked as the studio checks a look, and as its Add does: not the folder or
    the name of one of the studio's own looks (the studio would refuse to add it)."""
    key = os.path.basename(os.path.normpath(folder))
    if os.path.islink(os.path.normpath(folder)):
        raise looks.LookError(f'"{key}" is a link: a look is a plain folder.')
    plain_files(looks, folder)
    look = looks.check(folder, key)
    if os.path.isdir(os.path.join(looks.BUILT_IN, key)):
        raise looks.LookError(f'The studio has a look called "{key}" already: give your look\'s folder another name.')
    if looks._same(look["name"]) in looks.studio_names():
        raise looks.LookError("That name belongs to a look of the studio: give your look another name.")
    return look


def build_zip(folder: str, dest: str) -> str:
    """The look as <key>.zip with its folder inside (as zipping the folder gives), always the same bytes."""
    key = os.path.basename(os.path.normpath(folder))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for name in look_files(folder):
            info = zipfile.ZipInfo(f"{key}/{name}", ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3  # "made on Unix": Python writes 0 on Windows, so the bytes (and sha256) differed
            info.external_attr = 0o644 << 16
            with open(os.path.join(folder, name), "rb") as f:
                z.writestr(info, f.read())
    os.replace(tmp, dest)
    return dest


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 16), b""):
            h.update(block)
    return h.hexdigest()


def read_json(path: str, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path: str, data) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, path)


# An issue form arrives as "### <label>\n\n<value>" per field (GitHub's own layout).
FIELD = re.compile(r"^### (.+?)\s*\n+(.*?)(?=^### |\Z)", re.S | re.M)
ATTACHMENT = re.compile(r"https://github\.com/user-attachments/files/\d+/[A-Za-z0-9._%()\-]+?\.zip")


def form_fields(body: str) -> dict:
    """{label: value} of an issue made with the look form. "_No response_" = empty."""
    out = {}
    for label, value in FIELD.findall(body or ""):
        value = value.strip()
        out[label.strip()] = "" if value == "_No response_" else value
    return out


def zip_link(body: str) -> str:
    """The zip attached in the form (GitHub turns an upload into a link like this)."""
    m = ATTACHMENT.search(body or "")
    return m.group(0) if m else ""
