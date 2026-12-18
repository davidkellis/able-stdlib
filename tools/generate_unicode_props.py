"""Generate the pinned Unicode 16 general-category and script range tables.

Writes src/text/unicode_props_data.able (encoded range tables read by
src/text/unicode_props.able) and src/text/unicode_props_sources.json.

Usage: python3 tools/generate_unicode_props.py <dir holding UnicodeData.txt,
Scripts.txt and PropList.txt of Unicode 16.0.0>

Each table is a string of comma-separated hex fields, two per range: the gap
from the end of the previous range (initially 0) to the range's first code
point, then the range's last minus first code point. Ranges are sorted,
disjoint and never adjacent. Tables:
- every general category (Lu ... Cn) and its one-letter group; `C` includes
  `Cn` (unassigned code points), as in the Unicode Standard;
- every script of Scripts.txt under its long name (`Latin`, `Old_Italic`);
- `Any` (all code points), `White_Space`, and `Word` (L | M | Nd | Pc), the
  sets behind the Unicode-aware `\\s` and `\\w`.
"""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
VERSION = "16.0.0"
SOURCES = {
    "UnicodeData.txt": "ff58e5823bd095166564a006e47d111130813dcf8bf234ef79fa51a870edb48f",
    "Scripts.txt": "9e88f0a677df47311106340be8ede2ecdacd9c1c931831218d2be6d5508e0039",
    "PropList.txt": "53d614508e2a0b2305a8aa21cd60d993de9326cdf65993660dfcce4503548583",
}
LEAVES = ["Lu", "Ll", "Lt", "Lm", "Lo", "Mn", "Mc", "Me", "Nd", "Nl", "No",
          "Pc", "Pd", "Ps", "Pe", "Pi", "Pf", "Po", "Sm", "Sc", "Sk", "So",
          "Zs", "Zl", "Zp", "Cc", "Cf", "Cs", "Co", "Cn"]


def checked(path, digest):
    data = path.read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    if digest is not None and actual != digest:
        raise ValueError(f"{path.name}: sha256 {actual}, expected {digest}")
    return data.decode("utf-8"), actual


def read_categories(text):
    category = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        f = lines[i].split(";")
        cp = int(f[0], 16)
        if f[1].endswith("First>"):
            end = int(lines[i + 1].split(";")[0], 16)
            for c in range(cp, end + 1):
                category[c] = f[2]
            i += 2
            continue
        category[cp] = f[2]
        i += 1
    sets = {name: set() for name in LEAVES}
    for cp in range(0x110000):
        sets[category.get(cp, "Cn")].add(cp)
    return sets


def read_property_file(text):
    values = {}
    for line in text.splitlines():
        fields = [x.strip() for x in line.split("#")[0].split(";")]
        if len(fields) < 2:
            continue
        parts = fields[0].split("..")
        values.setdefault(fields[1], set()).update(range(int(parts[0], 16), int(parts[-1], 16) + 1))
    return values


def ranges(points):
    out = []
    for cp in sorted(points):
        if out and out[-1][1] + 1 == cp:
            out[-1][1] = cp
        else:
            out.append([cp, cp])
    return out


def encode(rows):
    fields = []
    previous = 0
    for lo, hi in rows:
        fields += [lo - previous, hi - lo]
        previous = hi
    return ",".join(format(v, "x") for v in fields)


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    data = Path(sys.argv[1])
    texts, digests = {}, {}
    for name, digest in SOURCES.items():
        texts[name], digests[name] = checked(data / name, digest)
    categories = read_categories(texts["UnicodeData.txt"])
    tables = {}
    for leaf in LEAVES:
        tables[leaf] = categories[leaf]
    for group in "LMNPSZC":
        tables[group] = set().union(*(categories[leaf] for leaf in LEAVES if leaf[0] == group))
    tables["Any"] = set(range(0x110000))
    props = read_property_file(texts["PropList.txt"])
    tables["White_Space"] = props["White_Space"]
    tables["Word"] = tables["L"] | tables["M"] | categories["Nd"] | categories["Pc"]
    scripts = read_property_file(texts["Scripts.txt"])
    for script in sorted(scripts):
        if script in tables:
            raise ValueError(f"script name {script} collides with a category")
        tables[script] = scripts[script]

    header = [
        "package unicode_props",
        f"## Generated Unicode {VERSION} by tools/generate_unicode_props.py; do not edit.",
        "## Copyright Unicode, Inc.; see unicode.LICENSE.txt. Inputs: unicode_props_sources.json.",
        "## Encoding: comma-separated hex pairs `gap,length-1` per range (see unicode_props.able).",
        "",
    ]
    out = list(header)
    out.append("## The encoded table named `name`, or nil when there is none.")
    out.append("fn unicode_props_text(name: String) -> ?String {")
    counts = {}
    for name, points in tables.items():
        rows = ranges(points)
        counts[name] = len(rows)
        out.append(f'  if name == "{name}" {{ return "{encode(rows)}" }}')
    out.append("  nil")
    out.append("}")
    out.append("")
    (ROOT / "src/text/unicode_props_data.able").write_text("\n".join(out))

    manifest = dict(
        version=VERSION,
        generator_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        tables=len(counts),
        ranges=sum(counts.values()),
        sources={name: dict(url=f"https://www.unicode.org/Public/{VERSION}/ucd/{name}",
                            sha256=digests[name]) for name in SOURCES},
    )
    (ROOT / "src/text/unicode_props_sources.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("generated", len(counts), "tables,", sum(counts.values()), "ranges")


if __name__ == "__main__":
    main()
