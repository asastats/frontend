#!/usr/bin/env python
"""Download every shipped typeface in the subsets the site's languages need.

Reads the families from static/css/typefaces.json and the weights from the
files already in static/fonts, asks Google Fonts' css2 API for them, and saves
one woff2 per family, subset and weight, plus static/fonts/unicode-ranges.json
for build-typefaces.py. Rerun build-typefaces.py afterwards.

    python fetch-font-subsets.py                 every family
    python fetch-font-subsets.py nunito oswald   families whose slug matches
    python fetch-font-subsets.py --dry-run       report, write nothing

Why, and why not CJK: docs/logbook.md, website/fetch-font-subsets.py.
"""

import argparse
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict

HERE = pathlib.Path(__file__).parent
FONT_DIR = HERE / "static" / "fonts"
PAIRINGS = HERE / "static" / "css" / "typefaces.json"
RANGES = FONT_DIR / "unicode-ranges.json"

#: hr, pl, tr, id and the others need latin-ext; uk needs cyrillic.
SUBSETS = ("latin", "latin-ext", "cyrillic")

CSS_API = "https://fonts.googleapis.com/css2"
#: css2 answers woff2 only to a browser it knows supports it.
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)

FILENAME = re.compile(r"^(?P<slug>.+)-v\d+-(?P<subsets>[\w-]+?)-(?P<variant>[a-z0-9_]+)\.woff2$")
BLOCK = re.compile(r"/\*\s*(?P<subset>[\w-]+)\s*\*/\s*@font-face\s*\{(?P<body>[^}]*)\}")
WEIGHT_OF = {"regular": "400"}
VARIANT_OF = {"400": "regular"}


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def families():
    """Return every family name the theme pairings use."""
    pairs = json.loads(PAIRINGS.read_text())
    return sorted({family for roles in pairs.values() for family in roles.values()})


def weights_on_disk():
    """Return {slug: {"400", "700", ...}} from the woff2 files present."""
    found = defaultdict(set)
    for path in FONT_DIR.glob("*.woff2"):
        match = FILENAME.match(path.name)
        if match:
            for variant in match.group("variant").split("_"):
                found[match.group("slug")].add(WEIGHT_OF.get(variant, variant))
    return found


def fetch(url, binary=False):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read()
    return data if binary else data.decode()


def faces(family, weights):
    """Return [(subset, weight, url, unicode_range)] for one family."""
    spec = family + ":wght@" + ";".join(sorted(weights, key=int))
    query = urllib.parse.urlencode({"family": spec, "display": "swap"})
    css = fetch(f"{CSS_API}?{query}")
    out = []
    for block in BLOCK.finditer(css):
        body = block.group("body")
        weight = re.search(r"font-weight:\s*(\d+)", body).group(1)
        style = re.search(r"font-style:\s*(\w+)", body).group(1)
        url = re.search(r"url\((https://[^)]+\.woff2)\)", body)
        urange = re.search(r"unicode-range:\s*([^;]+);", body)
        if style == "normal" and url and urange:
            out.append((block.group("subset"), weight, url.group(1), urange.group(1).strip()))
    return out


def plan(family, weights):
    """Group the faces into files: one per subset and distinct url.

    A variable family answers the same url for every weight, so the weights
    share one file, named `<slug>-v<N>-<subset>-regular_700.woff2`.
    """
    slug = slugify(family)
    by_url = defaultdict(list)
    ranges = {}
    for subset, weight, url, urange in faces(family, weights):
        if subset in SUBSETS:
            by_url[(subset, url)].append(weight)
            ranges[subset] = urange
    files = []
    for (subset, url), found in sorted(by_url.items()):
        version = re.search(r"/v(\d+)/", url)
        variant = "_".join(VARIANT_OF.get(w, w) for w in sorted(set(found), key=int))
        name = f"{slug}-v{version.group(1) if version else 0}-{subset}-{variant}.woff2"
        files.append((name, url, subset))
    return files, ranges


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("filters", nargs="*", help="only slugs containing one of these")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    on_disk = weights_on_disk()
    manifest = json.loads(RANGES.read_text()) if RANGES.is_file() else {}
    missing = defaultdict(list)
    written = failed = 0

    for family in families():
        slug = slugify(family)
        if args.filters and not any(f in slug for f in args.filters):
            continue
        weights = on_disk.get(slug) or {"400"}
        try:
            files, ranges = plan(family, weights)
            if not files:  # the API now and then answers empty; once more
                time.sleep(2)
                files, ranges = plan(family, weights)
        except (urllib.error.URLError, AttributeError) as error:
            print(f"  {family:<24} FAILED: {error}")
            failed += 1
            continue
        got = {subset for _, _, subset in files}
        for subset in SUBSETS:
            if subset not in got:
                missing[subset].append(family)
        print(f"  {family:<24} {len(files)} files ({', '.join(sorted(got))})")
        if args.dry_run or not files:
            continue

        keep = set()
        for name, url, subset in files:
            target = FONT_DIR / name
            if not target.is_file():
                target.write_bytes(fetch(url, binary=True))
                written += 1
                time.sleep(0.1)
            keep.add(name)
            manifest[name] = ranges[subset]
        # The family's files from earlier runs or from gwfh, now replaced.
        for old in FONT_DIR.glob(f"{slug}-v*.woff2"):
            match = FILENAME.match(old.name)
            if match and match.group("slug") == slug and old.name not in keep:
                old.unlink()
                manifest.pop(old.name, None)

    if not args.dry_run:
        RANGES.write_text(json.dumps(dict(sorted(manifest.items())), indent=1) + "\n")

    print(f"\nnew files: {written}, failed families: {failed}")
    for subset, names in sorted(missing.items()):
        print(f"no {subset} in Google Fonts for: {', '.join(names)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
