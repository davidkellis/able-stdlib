"""Generate the pinned Unicode 16 character property and case tables.

Writes src/text/string_char_data.able (encoded run tables read by
string_char_tables.able) and src/text/unicode_char_sources.json.

Each table is a string of comma-separated hex fields. Property tables hold
`lo,hi,stride` runs; case tables hold `lo,hi,stride,delta` runs (delta may be
negative). A code point is in a run when lo <= cp <= hi and (cp - lo) is a
multiple of stride. Runs are sorted by lo and never overlap.
"""
from pathlib import Path
import argparse
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
VERSION = "16.0.0"
SOURCES = {
    "UnicodeData.txt": "ff58e5823bd095166564a006e47d111130813dcf8bf234ef79fa51a870edb48f",
    "DerivedCoreProperties.txt": "39d35161f2954497f69e08bdb9e701493f476a3d30222de20028feda36c1dabd",
    "PropList.txt": "53d614508e2a0b2305a8aa21cd60d993de9326cdf65993660dfcce4503548583",
}


def read_property(path, name):
    members = set()
    for line in path.read_text().splitlines():
        fields = [x.strip() for x in line.split("#")[0].split(";")]
        if len(fields) < 2 or fields[1] != name:
            continue
        parts = fields[0].split("..")
        members.update(range(int(parts[0], 16), int(parts[-1], 16) + 1))
    return members


def read_unicode_data(path):
    digits, upper, lower = set(), {}, {}
    lines = path.read_text().splitlines()
    i = 0
    while i < len(lines):
        f = lines[i].split(";")
        cp = int(f[0], 16)
        if f[1].endswith("First>"):
            end = int(lines[i + 1].split(";")[0], 16)
            if f[2] == "Nd":
                digits.update(range(cp, end + 1))
            i += 2
            continue
        if f[2] == "Nd":
            digits.add(cp)
        if f[12]:
            upper[cp] = int(f[12], 16)
        if f[13]:
            lower[cp] = int(f[13], 16)
        i += 1
    return digits, upper, lower


def runs(points):
    """Group sorted (cp, delta) pairs into constant-stride, constant-delta runs."""
    out = []
    for cp, delta in points:
        if out:
            lo, hi, stride, d = out[-1]
            gap = cp - hi
            if d == delta and ((stride == 0 and gap in (1, 2)) or (stride and gap == stride)):
                out[-1] = [lo, cp, gap, d]
                continue
        out.append([cp, cp, 0, delta])
    for run in out:
        run[2] = run[2] or 1
    return out


def encode(rows, with_delta):
    fields = []
    for lo, hi, stride, delta in rows:
        fields += [lo, hi, stride] + ([delta] if with_delta else [])
    return ",".join(("-" + format(-v, "x")) if v < 0 else format(v, "x") for v in fields)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--unicode-data", required=True, type=Path,
                        help="directory containing the original Unicode 16 files")
    data = parser.parse_args().unicode_data
    for name, digest in SOURCES.items():
        if hashlib.sha256((data / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Unicode input differs from pinned version: " + name)
    digits, upper, lower = read_unicode_data(data / "UnicodeData.txt")
    derived = data / "DerivedCoreProperties.txt"
    tables = [
        ("alphabetic", runs((cp, 0) for cp in sorted(read_property(derived, "Alphabetic"))), False),
        ("uppercase", runs((cp, 0) for cp in sorted(read_property(derived, "Uppercase"))), False),
        ("lowercase", runs((cp, 0) for cp in sorted(read_property(derived, "Lowercase"))), False),
        ("decimal_digit", runs((cp, 0) for cp in sorted(digits)), False),
        ("to_upper", runs((cp, upper[cp] - cp) for cp in sorted(upper)), True),
        ("to_lower", runs((cp, lower[cp] - cp) for cp in sorted(lower)), True),
    ]
    whitespace = sorted(read_property(data / "PropList.txt", "White_Space"))
    expected_ws = [9, 10, 11, 12, 13, 32, 133, 160, 5760] + list(range(8192, 8203)) + [8232, 8233, 8239, 8287, 12288]
    if whitespace != expected_ws:
        raise ValueError("White_Space differs from the hand-written char_is_whitespace")
    out = [
        "package string",
        f"## Generated Unicode {VERSION} by tools/generate_char_tables.py; do not edit.",
        "## Copyright Unicode, Inc.; see unicode.LICENSE.txt. Inputs: unicode_char_sources.json.",
        "## Encoding: comma-separated hex runs `lo,hi,stride` (+ `,delta` for case maps).",
        "",
    ]
    for name, rows, with_delta in tables:
        out.append(f"## {len(rows)} runs.")
        out.append(f'private fn {name}_table_text() -> String {{ "{encode(rows, with_delta)}" }}')
        out.append("")
    (ROOT / "src/text/string_char_data.able").write_text("\n".join(out))
    manifest = dict(
        version=VERSION,
        generator_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        runs={name: len(rows) for name, rows, _ in tables},
        sources={name: dict(url=f"https://www.unicode.org/Public/{VERSION}/ucd/{name}",
                            sha256=digest) for name, digest in SOURCES.items()},
    )
    (ROOT / "src/text/unicode_char_sources.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("generated", {name: len(rows) for name, rows, _ in tables})


if __name__ == "__main__":
    main()
