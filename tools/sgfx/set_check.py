#!/usr/bin/env python3
"""set_check.py NAME - one of the quick checks of the sprite files that check_all.sh runs. Prints what is wrong, exit code 1 if anything is.

lists      soviet.pnml, arctic.pnml and tropic.pnml say what the sprite files are (sizes, offsets), so they were written last
files      every sprite of the lists exists in all zoom levels with a meta file, and nothing belonging to it is uncommitted
ids        no sprite id has two jobs
keys       no visible key colour, company magenta or water cyan (more than 8 px) is left in a 4x sprite (the build cleans 1x and 2x: finish.py cc_fringe)
links      every relative link and every tools/ path in the documentation exists
index      docs/TOOLS.md matches the scripts (tool_index.py)
private    no home folder, e-mail address, token or webhook in the files of the repository
glow       every sprite that OpenGFX animates (flames, lamps) has animated pixels too, in 8bpp and all 32bpp masks (glow.py)
qa         no test pictures in git
"""
import sgfx_env; sgfx_env.help(__doc__)
import collections, glob, json, os, re, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
os.chdir(ROOT)
S = "sprites/soviet/"


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout.splitlines()


def lists():
    """Write the lists again and compare; the files are put back as they were."""
    names = [S + n for n in ("soviet.pnml", "arctic.pnml", "tropic.pnml")]
    old = {n: open(n, "rb").read() for n in names}
    try:
        for c in (["palettize.py", "--pnml"], ["climate_pnml.py"]):
            subprocess.run([sys.executable, "-W", "ignore", "tools/sgfx/" + c[0]] + c[1:], check=True, stdout=subprocess.DEVNULL)
        bad = []
        for n in names:
            a, b = old[n].decode().splitlines(), open(n).read().splitlines()
            d = len(set(b) ^ set(a))
            if d:
                bad.append("%s: %d lines differ from the sprite files (run palettize.py --pnml and climate_pnml.py, commit)" % (n, d))
    finally:
        for n in names:
            open(n, "wb").write(old[n])
    return bad


def files():
    bad = [l for l in git("status", "--porcelain", "--", "sprites", "lang", "tools", "docs", "Makefile", "Makefile.config")]
    bad = ["not committed: " + l for l in bad]
    want = set()
    for n in glob.glob(S + "**/*.pnml", recursive=True) + glob.glob("sprites/extra/**/*.pnml", recursive=True):
        want |= set(re.findall(r'"(sprites/soviet/[^"]+\.png)"', open(n).read()))
    bad += ["missing: " + f for f in sorted(want) if not os.path.exists(f)]
    ids = {os.path.basename(f)[:-4] for f in want if re.fullmatch(r"\d+\.png", os.path.basename(f))}
    bad += ["no meta file: %s" % i for i in sorted(ids) if not os.path.exists(S + "meta/%s.json" % i)]
    meta = {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(S + "meta/*.json")}      # the build reads the masks from here
    named = {S + "%s/%s_m.png" % (z, i) for i, m in meta.items() for z in ("z1", "z2", "z4") if z in m and m[z][4]}
    masks = {f: f in named for z in ("z1", "z2", "z4") for f in glob.glob(S + z + "/*_m.png")}
    bad += ["mask %s its meta file doesn't name" % f for f in masks if not masks[f]]
    bad += ["missing: " + f for f in named if f not in masks]
    return bad


def ids():
    import jobs
    c = collections.Counter(j["id"] for j in jobs.JOBS)
    return ["sprite %d has %d jobs" % (i, n) for i, n in c.items() if n > 1]


def keys():
    from concurrent.futures import ThreadPoolExecutor
    from PIL import Image

    def one(f):
        a = np.asarray(Image.open(f).convert("RGBA")).astype(int)
        n = int(((a[..., 3] > 24) & (a[..., 0] > 200) & (a[..., 1] < 60) & (a[..., 2] > 200)).sum())
        c = int(((a[..., 3] > 24) & (a[..., 0] < 40) & (a[..., 1] > 230) & (a[..., 2] > 230)).sum())
        return (n > 8 or c > 8) and "%s: %d magenta, %d cyan pixels" % (f, n, c)
    fs = [f for z in ("z4",) for f in glob.glob(S + z + "/*.png") if not f.endswith("_m.png")]
    with ThreadPoolExecutor(8) as ex:
        return [r for r in ex.map(one, fs) if r]


def links():
    bad = []
    for f in git("ls-files", "*.md"):
        t = open(f).read()
        d = os.path.dirname(f)
        for l in re.findall(r"\]\(([^)#\s]+)[^)]*\)", t):
            if not re.match(r"[a-z]+:", l) and not os.path.exists(os.path.join(d, l)):
                bad.append("%s: link to %s" % (f, l))
        for l in set(re.findall(r"\b((?:tools/sgfx|docs)/[\w./-]*\.(?:py|sh|md|nut))\b", t)):
            if not os.path.exists(l):
                bad.append("%s: names %s" % (f, l))
    return bad


def index():
    import tool_index
    f = "docs/TOOLS.md"
    return [] if os.path.exists(f) and open(f).read() == tool_index.text() else ["docs/TOOLS.md is out of date: run tools/sgfx/tool_index.py"]


def private():
    pat = r"/home/[a-z]+/|/Users/[a-z]+/|gh[pousr]_[A-Za-z0-9]{20,}|discord(app)?\.com/api/webhooks|sk-ant-|BEGIN [A-Z ]*PRIVATE KEY|[A-Za-z0-9._-]+@(gmail|gmx|web|outlook|hotmail|proton)\."
    r = subprocess.run(["git", "grep", "-nIE", pat, "--", ".", ":!tools/sgfx/set_check.py"], capture_output=True, text=True)
    return [l[:160] for l in r.stdout.splitlines()]


def qa():
    return ["in git: " + f for f in git("ls-files", "qa")]


def glow():
    import glow as G
    return G.check()


CHECKS = dict(lists=lists, files=files, ids=ids, keys=keys, links=links, index=index, private=private, glow=glow, qa=qa)

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in CHECKS:
        sys.exit(__doc__)
    bad = CHECKS[sys.argv[1]]()
    print("\n".join(bad[:40]) if bad else "ok")
    if len(bad) > 40:
        print("... and %d more" % (len(bad) - 40))
    sys.exit(1 if bad else 0)
