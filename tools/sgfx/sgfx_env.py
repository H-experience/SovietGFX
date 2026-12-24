"""sgfx_env.py - the settings of env.sh for Python tools, --help from the docstring, and argument checks."""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def _load():
    for f in (os.environ.get("SGFX_ENV"), os.path.join(ROOT, "sgfx.env"), os.path.expanduser("~/.config/sgfx.env")):
        if f and os.path.isfile(f):
            for line in open(f):
                m = re.match(r"([A-Z_]+)=(.*)", line.strip())
                if m:
                    os.environ.setdefault(m[1], os.path.expanduser(m[2]))
    os.makedirs(os.path.join(ROOT, "qa"), exist_ok=True)


_load()


def help(doc):
    """Print the tool's docstring and stop for -h / --help, or when a tool whose usage line needs arguments got none."""
    usage = (doc or "").strip().split("\n")[0]
    needs = re.match(r"\S+\.py [A-Z]", usage)
    if "-h" in sys.argv[1:] or "--help" in sys.argv[1:]:
        print((doc or "no description").strip())
        sys.exit(0)
    if needs and len(sys.argv) == 1:
        print((doc or "").strip(), file=sys.stderr)
        sys.exit(2)


def known(args, *allowed):
    """Stop if an argument (option flags left out) is in none of the allowed collections: a typing error in an id must not
    look like success."""
    ok = set()
    for a in allowed:
        ok.update(map(str, a))
    bad = [a for a in args if not a.startswith("--") and a not in ok]
    if bad:
        sys.exit("%s: unknown here: %s" % (os.path.basename(sys.argv[0]), " ".join(bad[:20])))
