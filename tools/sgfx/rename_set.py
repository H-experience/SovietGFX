#!/usr/bin/env python3
"""rename_set.py NAME SHORT [--url URL] [--author NAME] - turn a copy of this repo into a set of its own: name, ids, first changelog.

The first step of a new theme (docs/guide/new-theme.md). NAME: letters and digits, like LondonGFX. SHORT: exactly four letters or digits,
which no other base set uses. By the short name and the GRF id OpenTTD and BaNaNaS tell sets apart: with ours still in it, the new set
would replace SovietGFX. Refuses to run twice, and in a repo whose `origin` is SovietGFX's. Prints what a person must write.
"""
import sgfx_env; sgfx_env.help(__doc__)
import glob, os, re, subprocess, sys, time

OLD, OLD_SHORT, OLD_GRFID, OLD_URL = "SovietGFX", "SOVG", r"\FFSG\01", "https://github.com/H-experience/SovietGFX"
a = sys.argv[1:]
opt = lambda k: (a.pop(a.index(k) + 1), a.remove(k))[0] if k in a else None
url, author = opt("--url") or "", opt("--author") or "NAME OF THE AUTHOR"
if len(a) != 2 or not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{2,30}", a[0]) or not re.fullmatch(r"[A-Za-z0-9]{4}", a[1]):
    sys.exit("rename_set.py NAME SHORT: NAME in letters and digits, SHORT exactly four of them")
name, short = a[0], a[1].upper()
if short in (OLD_SHORT, "OGFX", "OGF2"):
    sys.exit(short + " is taken")
os.chdir(sgfx_env.ROOT)
origin = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip()
if origin.lower().removesuffix(".git").endswith("/sovietgfx"):
    sys.exit("origin is still SovietGFX's repo. First: git remote rename origin upstream (and set your own origin)")


def edit(path, *pairs):
    s = open(path, encoding="utf-8").read()
    for old, new in pairs:
        if old not in s:
            sys.exit("%s: '%s' not found. Is this set renamed already?" % (path, old))
        s = s.replace(old, new)
    open(path, "w", encoding="utf-8").write(s)


grfid = r"\FF%s\01" % short[:2]
edit("Makefile.config", ("?= " + OLD, "?= " + name), (":= " + OLD_SHORT, ":= " + short), ("?= sovietgfx", "?= " + name.lower()))
edit("sprites/extra/extra-header.pnml", (OLD_GRFID, grfid))
edit(".gitignore", ("sovietgfx-*", name.lower() + "-*"))
edit("bananas.ini", ("name = " + OLD, "name = " + name), (OLD_URL, url), ("tags = soviet, ussr, ", "tags = "),
     ("Hexperience, based on OpenGFX", author + ", based on SovietGFX by Hexperience and OpenGFX"))
for f in glob.glob("lang/*.lng"):
    edit(f, (OLD, name), ("Hexperience", author))
h = "%s 0.1 (%s)" % (name, time.strftime("%-d %b %Y"))
open("changelog.txt", "w").write("%s\n%s\n- First test version, based on SovietGFX\n" % (h, "-" * len(h)))
print("%s, short name %s, GRF id %s. Now write yourself:" % (name, short, grfid))
print("  README.md                  title, text, pictures; keep License and the credits of OpenGFX, add SovietGFX by Hexperience")
print("  bananas_description.txt    at most 511 characters")
print("  lang/*.lng                 'a Soviet-styled base graphics set' in five languages")
print("  docs/guide/design.md       the design rules of your theme")
