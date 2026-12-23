# Community looks for Biniru Music Lab

Looks for the lyric videos of [Biniru Music Lab](https://github.com/Biniruprojects/biniru-music-lab), made and shared
by its users. A **look** is how a lyric video looks: the background, the letters, how the words light up, how the
picture moves with the music. A look is a folder with a `look.json` and a few GLSL shaders, nothing else: no
JavaScript, nothing that can read or send your files. The format: [LOOK-FORMAT.md](https://github.com/Biniruprojects/biniru-music-lab/blob/main/docs/LOOK-FORMAT.md).

**See them all:** [musiclab.biniruprojects.com/looks](https://musiclab.biniruprojects.com/looks/)

## Get a look

- **In the studio:** open a song's Lyric video tab, click **Browse community looks…**, then **Add**.
- **From the website:** click **Download (.zip)**, then in the studio **Add a look… (.zip)**.
- **From here:** every look is in [`looks/`](looks); the ready zips are in [`dist/`](dist).

## Share your own look

1. Make it: in the studio, **Make a look with AI…** gives a prompt for ChatGPT or Claude, which make the zip for you.
   Or write it yourself ([LOOK-FORMAT.md](https://github.com/Biniruprojects/biniru-music-lab/blob/main/docs/LOOK-FORMAT.md)).
2. Add it to your studio and try it on a few songs.
3. In the studio, choose your look, click **Share with the community…**, then **Save the zip and open GitHub**: the
   zip goes to your Downloads folder and the form opens here, with the name, your name and the licence already filled
   in. Drag the zip into the form and click **Create**. (You can also open the form yourself: **Issues › New issue ›
   Share a look**. You need a free GitHub account. What you send is public: the look, your GitHub name and the maker's
   name.)
4. A check runs at once: the same check as **Add a look…** in the studio. Something wrong? It says what, in a comment.
   Made with AI? Paste that comment into the assistant, ask for a new zip, edit the issue and drag the new zip in.
5. When it passes, it becomes a pull request, and a person looks at it. Once that is merged, your look is in the
   gallery, in the studio and on the website.

Developers can also open a pull request with a folder `looks/<your-look>/` (only that folder).

**A new version** of your own look: the same folder name, a higher `version` in `look.json`, and its folder name in
the form's field *Update of your own look*.

## The rules

- **Only `look.json`, `.glsl` files and a licence text** (`LICENSE.txt`). At most 1 MB unpacked (a look is a few KB).
- **Made by you**, alone or with an AI assistant. **No code copied** from Shadertoy or anywhere else: most shaders there
  may not be shared under the licences below.
- **Licence MIT, CC0 or CC-BY**, written in `look.json` and in `LICENSE.txt`. Everyone may use, share and change every
  community look.
- **No brand names, logos or real people.** A look in the style of a rhythm game is fine; the name of that game is not.
- **Nothing hateful, sexual or meant to hurt.**
- **A name that is still free:** not one of the studio's own looks (plain, kinetic-type, particle-words, neon-grid,
  tunnel-flight, liquid-dream) and not one already here. Both the folder name and the name people see count
  ("Paper Dahlia" and "paper dahlia" are the same). Taken? The check suggests one that is free.

Something wrong with a look here? **Issues › New issue › Report a look.** We take it out of the list; people who already
added it keep their copy.

## How it works (for maintainers)

| file | what |
|---|---|
| `looks/<key>/` | the look, plus `community.json` (who sent it in, when) and `preview.webp` |
| `dist/<key>.zip` | built from the folder, always the same bytes |
| `index.json` | the list the studio and the website read: name, maker, licence, version, the zip's sha256 and size |
| `tools/check_look.py` | checks folders or zips with Biniru Music Lab's own `app/looks.py` |
| `tools/submission.py` | a form: fetch the zip, check it, open a pull request or say what is wrong |
| `tools/build_index.py` | after a merge: `dist/` and `index.json` |
| `.github/workflows/` | `check.yml` (every form and pull request), `publish.yml` (after a merge) |

The check never runs anything from a submission: it reads `look.json` and the GLSL text. It always runs from the main
branch, never from the pull request it checks.

On your own PC: `python tools/check_look.py --studio <path to biniru-music-lab> looks/<key>` and
`python -m unittest discover -s tests` (with `MUSICLAB_STUDIO` set).

## Licence

Every look has its own licence (MIT, CC0 or CC-BY): see the `LICENSE.txt` in its folder and its `look.json`. The tools
and texts of this repository are MIT ([LICENSE](LICENSE)).
