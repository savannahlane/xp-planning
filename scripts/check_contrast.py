#!/usr/bin/env python3
"""WCAG 2.x contrast check for every colour pairing the dashboard uses.

Colour values are read from assets/dashboard.css (custom properties) and from the map
fill tables in assets/dashboard.js, so the report follows the code. The list of pairings
(which colour sits on which) is written out below; when you add a new combination to the
CSS, add it here too.

Thresholds: 4.5:1 for text, 3:1 for graphical objects and UI boundaries (WCAG 1.4.3, 1.4.11).
Exit status 1 if any pairing fails.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "assets" / "dashboard.css").read_text()
JS = (ROOT / "assets" / "dashboard.js").read_text()

VARS = dict(re.findall(r"--([a-z0-9-]+):\s*(#[0-9A-Fa-f]{6})", CSS))


def v(name):
    return VARS[name].upper()


def lum(hex_):
    r, g, b = (int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


WHITE = "#FFFFFF"
TEXT, MUTED = v("granicus-near-black"), v("text-muted")
RED, DRED = v("granicus-red"), v("granicus-dark-red")
BLUE, DBLUE = v("granicus-blue"), v("granicus-dark-blue")
GREEN, DGREEN = v("granicus-green"), v("granicus-dark-green")
YELLOW, DYELLOW = v("granicus-yellow"), v("granicus-dark-yellow")
GRAY = v("granicus-light-gray")
BT1, BT2, GT1, GT2 = v("blue-tint-1"), v("blue-tint-2"), v("green-tint-1"), v("green-tint-2")
YT, RT = v("yellow-tint"), v("red-tint")
LINE = v("line")
CANVAS, CONTROL = v("canvas"), v("control")

# (what it is, foreground, background, minimum ratio)
PAIRS = [
    ("Body text on page", TEXT, WHITE, 4.5),
    ("Body text on light gray (code, chips, table header)", TEXT, GRAY, 4.5),
    ("Muted text on page", MUTED, WHITE, 4.5),
    ("Muted text on light gray", MUTED, GRAY, 4.5),
    ("Muted text on yellow tint (note)", MUTED, YT, 4.5),
    ("Body text on yellow tint (open-seat card)", TEXT, YT, 4.5),
    ("Muted text on yellow tint (open-seat card)", MUTED, YT, 4.5),
    ("Muted text on red tint (bucket card)", MUTED, RT, 4.5),
    ("Body text on red tint (bucket card)", TEXT, RT, 4.5),
    ("Link, dark red on page", DRED, WHITE, 4.5),
    ("Failure text, dark red on red tint", DRED, RT, 4.5),
    ("Failure text, dark red on white (gap number, Needs a territory)", DRED, WHITE, 4.5),
    ("Enterprise tag, dark blue on blue tint", DBLUE, BT1, 4.5),
    ("Enterprise text link, dark blue on page", DBLUE, WHITE, 4.5),
    ("Info pill, dark blue on blue tint", DBLUE, BT1, 4.5),
    ("Dark blue on yellow tint (seat superscript on open card)", DBLUE, YT, 4.5),
    ("Local MM tag, dark green on green tint", DGREEN, GT1, 4.5),
    ("Pass pill, dark green on green tint", DGREEN, GT1, 4.5),
    ("Pipeline badge, dark green on page", DGREEN, WHITE, 4.5),
    ("Open-seat chip, near-black on brand yellow", TEXT, YELLOW, 4.5),
    ("Selected filter button, white on dark blue", WHITE, DBLUE, 4.5),
    ("Body text on page canvas", TEXT, CANVAS, 4.5),
    ("Muted text on page canvas", MUTED, CANVAS, 4.5),
    ("Section number and header button, dark blue on page", DBLUE, WHITE, 4.5),
    ("Header button hover, dark blue on blue tint", DBLUE, BT1, 4.5),
    ("Gap figure label, dark red on page", DRED, WHITE, 4.5),
    ("Unofficial: dark yellow as text on page (not used; shown for the record)", DYELLOW, WHITE, 4.5),
    ("Unofficial: white on brand yellow (not used; shown for the record)", WHITE, YELLOW, 4.5),
    ("Unofficial: white on brand green (not used; shown for the record)", WHITE, GREEN, 4.5),
]

NONTEXT = [
    ("Focus ring, dark blue on page", DBLUE, WHITE, 3.0),
    ("Focus ring, dark blue on page canvas", DBLUE, CANVAS, 3.0),
    ("Search box and button-group outline on page", CONTROL, WHITE, 3.0),
    ("Search box and button-group outline on page canvas", CONTROL, CANVAS, 3.0),
    ("Focus ring, dark blue on light gray", DBLUE, GRAY, 3.0),
    ("Bar fill (Enterprise), dark blue on bar track", DBLUE, GRAY, 3.0),
    ("Bar fill (Local MM), dark green on bar track", DGREEN, GRAY, 3.0),
    ("Bucket card border and hatch, brand red on page", RED, WHITE, 3.0),
    ("Hatch lines, brand red on red tint", RED, RT, 3.0),
    ("Open-seat dashed border, near-black on yellow tint", TEXT, YT, 3.0),
    ("Note left rule (dashed), near-black on yellow tint", TEXT, YT, 3.0),
    ("Tooltip and control borders, near-black on page", TEXT, WHITE, 3.0),
    ("Gray no-accounts dots on near-white", "#767676", "#F7F7F7", 3.0),
]

DECORATIVE = [
    ("Card and table hairline, unofficial gray on page (decorative; content is not carried by it)", LINE, WHITE),
]


def map_pairs():
    out = []
    for name in ("ENT_FILLS", "MM_FILLS"):
        block = re.search(name + r"\s*=\s*\[(.*?)\];", JS, re.S).group(1)
        for i, (f, t) in enumerate(re.findall(r'f:\s*"(#[0-9A-Fa-f]{6})",\s*t:\s*"(#[0-9A-Fa-f]{6})"', block)):
            out.append((f"Map label, {name} shade {i + 1}: {t.upper()} on {f.upper()}", t.upper(), f.upper(), 4.5))
    block = re.search(r"UNC_BINS\s*=\s*\[(.*?)\n\];", JS, re.S).group(1)
    for m in re.finditer(r'f:\s*"(#[0-9A-Fa-f]{6})",\s*t:\s*"(#[0-9A-Fa-f]{6})",\s*label:\s*"([^"]+)"', block):
        f, t, label = m.groups()
        out.append((f"Map label, uncovered share '{label}': {t.upper()} on {f.upper()}", t.upper(), f.upper(), 4.5))
    return out


def main():
    rows, fails = [], 0
    for kind, items in (("text", PAIRS + map_pairs()), ("non-text", NONTEXT)):
        for name, fg, bg, need in items:
            r = ratio(fg, bg)
            shown_for_record = "not used" in name
            ok = r >= need
            if not ok and not shown_for_record:
                fails += 1
            rows.append((kind, name, fg, bg, r, need, "pass" if ok else ("FAIL (not used)" if shown_for_record else "FAIL")))
    w = max(len(r[1]) for r in rows)
    print(f"{'pairing'.ljust(w)}  fg       bg       ratio  need  result")
    for kind, name, fg, bg, r, need, res in rows:
        print(f"{name.ljust(w)}  {fg}  {bg}  {r:5.2f}  {need:>4}  {res}")
    for name, fg, bg in DECORATIVE:
        print(f"{name.ljust(w)}  {fg}  {bg}  {ratio(fg, bg):5.2f}   n/a  decorative")
    print()
    print("Brand blue note: the guide lists blue as RGB 57 122 175 but hex #3879AF (56 121 175); the hex is used.")
    print(f"{fails} pairing(s) failing" if fails else "All pairings in use pass.")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
