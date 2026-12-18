# Regular expressions (`able.text.regex`)

Deterministic, RE2-style regular expressions: every search runs in time
linear in the pattern and the text, and constructs that need backtracking
(backreferences, lookaround) are rejected with `RegexUnsupportedFeature`.
The contract is spec §14.2; this page describes the matching rules, the
syntax and what each operation costs.

## Which match a search returns

Searches are **leftmost-first**, as in Perl, RE2, Go and Rust:

1. The match that starts leftmost wins.
2. Among the matches starting there, the one the pattern prefers wins:
   alternatives are tried left to right, greedy repeats (`*`, `+`, `?`,
   `{m,n}`) take as many repetitions as still let the rest match, lazy
   repeats (`*?`, `+?`, `??`, `{m,n}?`) as few.

| Pattern | Text | Match |
| --- | --- | --- |
| `a\|ab` | `ab` | `a` |
| `ab\|a` | `ab` | `ab` |
| `b\|ab` | `ab` | `ab` (starts further left) |
| `x*\|y` | `y` | the empty match at 0 |
| `<.+>` | `<a><b>` | `<a><b>` |
| `<.+?>` | `<a><b>` | `<a>` |
| `(a\|ab)(c\|bcd)(d*)` | `abcd` | `abcd`, groups `a`, `bcd`, `""` |

`match`, `is_match`, `find_all`, `replace` and `split` all follow these
rules. `RegexSet.iter` and `RegexScanner` keep the leftmost-longest
selection spec §14.2.4 gives them. A repeated group reports its last
iteration; when that iteration matched the empty string (`(a|)+` on `"a"`),
the group is that empty span, as in Perl and Python (Go reports `"a"`).

## Syntax

- Literals, `.`, bracket classes `[a-z]`, `[^...]`, groups `(...)`,
  `(?:...)`, `(?P<name>...)`, alternation `|`, anchors `^ $ \A \z`,
  quantifiers `* + ? {n} {n,} {n,m}` and their lazy forms with a trailing `?`.
- Escapes: `\t \n \r \f \v \a`, `\xHH`, `\x{H...}`, octal `\0oo`, escaped
  punctuation.
- Perl classes, Unicode-aware by default:
  - `\d`: decimal digits (`Nd`);
  - `\w`: letters, marks, decimal digits and connector punctuation
    (`L | M | Nd | Pc`);
  - `\s`: `White_Space`;
  - `\b` / `\B`: a boundary / no boundary between `\w` and non-`\w`;
  - `\D \W \S`: the complements.
- `\p{Name}`, `\pN` (one-letter name), `\P{Name}` and `\p{^Name}` (the
  complement): a general category (`L`, `Lu`, `Ll`, `Lt`, `Lm`, `Lo`, `M`,
  `Mn`, `Mc`, `Me`, `N`, `Nd`, `Nl`, `No`, `P`, `Pc`, `Pd`, `Ps`, `Pe`, `Pi`,
  `Pf`, `Po`, `S`, `Sm`, `Sc`, `Sk`, `So`, `Z`, `Zs`, `Zl`, `Zp`, `C`, `Cc`,
  `Cf`, `Cs`, `Co`, `Cn`; `C` includes the unassigned `Cn`), a script by its
  Unicode long name (`Latin`, `Greek`, `Han`, `Old_Italic`, ...; every script
  of Unicode 16) or `Any`. Names are case-sensitive; an unknown name is
  `RegexInvalidPattern`.
- The `u` flag: `(?-u)` makes `\d \w \s \b` ASCII (`[0-9]`, `[0-9A-Za-z_]`,
  `[\t\n\f\r ]`) for the rest of the enclosing group, `(?-u:...)` inside the
  group only, and `(?u)` turns Unicode back on. `RegexOptions.unicode =
  false` starts a pattern with the flag off. `\p{...}` is not affected. Other
  inline flags (`i`, `m`, `s`, `U`) are `RegexUnsupportedFeature`: use the
  matching `RegexOptions` fields.
- With `case_insensitive`, classes match by simple case folding, so
  `\p{Lu}` also matches `a`, and `\P{Lu}` matches neither `a` nor `A`.

## Costs

For a text of n scalars and a compiled program of m NFA states:

| Operation | Time | Notes |
| --- | --- | --- |
| `Regex.compile` | O(p log p) for a pattern of p scalars, plus O(r log r) per class of r ranges | `\w` and `\p{L}` hold several hundred ranges; their tables decode once per process |
| `match`, `is_match` | O(n * m) | O(n) to decode the text first |
| `find_all`, `replace`, `split` | O(n * m) over the whole text | the text is decoded once; each search resumes where the last match ended |
| class test on a non-ASCII scalar | O(log r) | binary search over sorted ranges; ASCII scalars use a 128-entry table in the capture-free engines |

Three engines give the same answers (the stdlib tests check them against
each other):

- capture patterns run a Pike VM whose thread list is kept in priority
  order (`regex_pike.able`);
- capture-free patterns run the same algorithm over flat per-state arrays
  with precomputed zero-width closures (`regex_nfa_fast.able`);
- on texts of 256 scalars or more, capture-free patterns use a lazily built
  DFA whose states are those priority-ordered thread lists, cut after their
  first accepting state as in RE2 (`regex_nfa_dfa.able`). Its table is
  bounded and rebuilt when full.

## Unicode data

`able.text.unicode_props` holds the Unicode 16.0.0 general-category, script,
`White_Space` and word-character tables as compact range strings, generated
by `tools/generate_unicode_props.py` from `UnicodeData.txt`, `Scripts.txt`
and `PropList.txt` (hashes in `src/text/unicode_props_sources.json`):

```
python3 tools/generate_unicode_props.py <dir with the three UCD files>
```

`unicode_props_ranges(name)` returns a table as flat `[first, last]` pairs
(O(r)); `unicode_props_contains` tests a code point in O(log r);
`is_unicode_word_char` is the `\w` / `\b` predicate.
