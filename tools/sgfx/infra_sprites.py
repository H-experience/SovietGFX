"""sheet.sprites() plus the ground tiles defined by tmpl_groundtiles(x, y) (3924-4041 etc.)."""
import glob, os, re
import sheet

GROUND = [(0, 64, 31, -31, 0), (80, 64, 31, -31, 0), (160, 64, 23, -31, 0), (240, 64, 23, -31, 0),
          (320, 64, 31, -31, 0), (398, 64, 31, -31, 0), (478, 64, 23, -31, 0), (558, 64, 23, -31, 0),
          (638, 64, 39, -31, -8), (718, 64, 39, -31, -8), (798, 64, 31, -31, -8), (878, 64, 31, -31, -8),
          (958, 64, 39, -31, -8), (1038, 64, 39, -31, -8), (1118, 64, 31, -31, -8), (1196, 64, 47, -31, -16),
          (1276, 64, 15, -31, 0), (1356, 64, 31, -31, -8), (1436, 64, 31, -31, -8)]


def sprites():
    s = sheet.sprites()
    for fn in glob.glob(os.path.join(sheet.ROOT, "sprites/base/*.pnml")):
        for m in re.finditer(r'base_graphics\s+\w+\((\d+),\s*"([^"]+)"\)\s*\{\s*tmpl_groundtiles\((\d+),\s*(\d+)\)', open(fn).read()):
            first, png, x, y = int(m.group(1)), m.group(2), int(m.group(3)), int(m.group(4))
            for i, (dx, w, h, xo, yo) in enumerate(GROUND):
                s[first + i] = (png, x + dx, y, w, h, xo, yo)
    return s
