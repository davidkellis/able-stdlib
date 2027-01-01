# Regular expressions (`able.text.regex`)

Deterministic, RE2-style regular expressions: every search runs in time
linear in the pattern and the text, and constructs that need backtracking
(backreferences, lookaround) are rejected with `RegexUnsupportedFeature`.
The contract is spec §14.2; this page describes the matching rules, the
syntax and what each operation costs.

## Using it

```able
import able.text.regex.{Regex}

fn main() -> !void {
  date := Regex.compile("(?<year>\\d{4})-(?<month>\\d\\d)")!

  found := date.match("due 2026-12, paid 2027-01") or { return void }
  print(found.matched)                 ## 2026-12
  print(found["year"]!)                ## 2026
  print(found.group("day") or { "?" }) ## ?

  for item in date.find_all("due 2026-12, paid 2027-01") {
    print(`${item["month"]!}/${item["year"]!}`)   ## 12/2026, then 01/2027
  }
  void
}
```

`found["name"]` is an error when the group took no part in the match;
`found.group("name")` gives nil then. Both take a number as well: `found[1]` is the
first group of the pattern, `found[0]` the whole match. `found.groups` lists all
groups in order, without the whole match.

`replace` puts a text, or what a function makes of each match, in the place of
the matches:

```able
import able.text.regex.{Regex}
import able.numbers.parse

fn main() -> !void {
  date := Regex.compile("(\\d{4})-(\\d\\d)")!
  print(date.replace("due 2026-12, paid 2027-01", "$2/$1")!)
  print(date.replace("due 2026-12, paid 2027-01") { found => `${found[1]!!}-${i32.parse(found[2]!!)!! + 1}` })

  word := Regex.compile("\\w+")!
  print(word.replace("a fine cup") { found => `<${found.matched}>` })
}
```

```
due 12/2026, paid 01/2027
due 2026-13, paid 2027-2
<a> <fine> <cup>
```

In the text `$1` stands for the first group, `$0` for the whole match, `\k<name>`
for a named one (written `"\\k<name>"`), and `$$` for a dollar sign. A text that
names a group the pattern does not have is an error.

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

Every search API follows these rules: `match`, `is_match`, `find_all`,
`replace`, `split`, `scan` (a `RegexScanner` yields what `find_all` yields
on the whole text, however the text is cut into chunks) and `RegexSet.iter`.
A repeated group reports its final successful iteration; when that
iteration matched the empty string (`(a|)+` on `"a"`), the group is that
empty span, 1-1, as in Perl and Python (Go reports 0-1).

`RegexSet.iter` selects like the alternation of its patterns in source
order: the leftmost start, then the match of the first pattern that matches
there. Every pattern whose own leftmost-first match is exactly that span is
reported, in source order; the next search resumes after the span (one
scalar later after an empty span).

| Patterns | Text | `iter` |
| --- | --- | --- |
| `a`, `ab` | `ab` | pattern 0 at 0-1 |
| `ab`, `a` | `ab` | pattern 0 at 0-2 |
| `ab`, `a.` | `ab` | patterns 0 and 1 at 0-2 |
| `a`, `aa`, `a+` | `aaX` | pattern 0 at 0-1; patterns 0 and 2 at 1-2 |

## Syntax

- Literals, `.`, bracket classes `[a-z]`, `[^...]`, groups `(...)`,
  `(?:...)`, `(?<name>...)` or `(?P<name>...)`, alternation `|`, anchors `^ $ \A \z`,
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
- Inline flags, as in RE2: `(?flags)` sets them for the rest of the
  enclosing group (later alternatives included), `(?flags:re)` inside `re`
  only; `(?i-s)` turns `i` on and `s` off. The options set the starting
  values.
  - `i`: case-insensitive (`case_insensitive`);
  - `m`: `^` and `$` also match after and before U+000A (`multiline`);
  - `s`: `.` also matches U+000A (`dot_matches_newline`);
  - `U`: swaps greedy and lazy repetition (`a+` prefers fewer, `a+?` more);
  - `u`: Unicode-aware `\d \w \s \b` (`unicode`); `(?-u)` makes them ASCII
    (`[0-9]`, `[0-9A-Za-z_]`, `[\t\n\f\r ]`). `\p{...}` is not affected.

  Unknown flags, an empty flag list and a `-` with nothing after it are
  `RegexInvalidPattern`; lookaround (`(?=`, `(?!`, `(?<=`, `(?<!`) is
  `RegexUnsupportedFeature`.
- Multi-line `$` matches before U+000A and at the end of the text; `^`
  after U+000A and at the start.
- With `case_insensitive`, classes match by simple case folding, so
  `\p{Lu}` also matches `a`, and `\P{Lu}` matches neither `a` nor `A`.

## Costs

For a text of n scalars and a compiled program of m NFA states:

| Operation | Time | Notes |
| --- | --- | --- |
| `Regex.compile` | O(p log p) for a pattern of p scalars, plus O(r log r) per class of r ranges | `\w` and `\p{L}` hold several hundred ranges; their tables decode once per process |
| `match`, `is_match` | O(n * m) | O(n) to decode the text first |
| `find_all`, `replace`, `split`, `scan`, `RegexSet.iter` | O(n * m) per search | the text is decoded once; each search resumes where the last match ended, but may have read further to rule out a preferred match, so k matches can cost O(k * n * m) (`a*b\|a` on a text of `a`s), as in RE2 |
| class test on a non-ASCII scalar | O(log r) | binary search over sorted ranges; ASCII scalars use a 128-entry table in the capture-free engines |

Three engines give the same answers for `Regex` searches (the stdlib tests
check them against each other):

- capture patterns run a Pike VM whose thread list is kept in priority
  order (`regex_pike.able`);
- capture-free patterns run the same algorithm over flat per-state arrays
  with precomputed zero-width closures (`regex_nfa_fast.able`);
- on texts of 256 scalars or more, capture-free patterns use a lazily built
  DFA whose states are those priority-ordered thread lists, cut after their
  first accepting state as in RE2 (`regex_nfa_dfa.able`). Its table is
  bounded and rebuilt when full.

`RegexScanner` runs the Pike VM one scalar at a time (`regex_scanner.able`)
and releases input no live thread or pending match needs; `RegexSet` runs
every pattern's Pike VM over the combined NFA at once
(`regex_set_iter.able`), so `iter` costs O(n * m) per match for m combined
states, and `matches` O(n * m) in all.

## Grapheme mode

With `RegexOptions.grapheme_mode` the units of a match are extended grapheme
clusters (`String.graphemes()`), so matches, captures and quantifier steps
begin and end between clusters (`regex_grapheme.able`):

- `.` takes one cluster that has no U+000A (`dot_matches_newline` lifts
  that), so `^.$` matches `e` + U+0301 and a flag;
- literal text matches whole clusters: `e` does not match within
  `e` + U+0301, and in a pattern `e` + U+0301 + `+` repeats that cluster;
- a class takes a cluster all of whose scalars it contains; a negated class
  takes every cluster its positive form does not.

The mode uses the Pike VM with cluster-boundary assertions; the text is
segmented once, O(n).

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
