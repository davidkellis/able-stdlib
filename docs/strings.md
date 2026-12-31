# String positions and their costs

`String` is immutable UTF-8 text. Every `String` method that takes or returns
a position, count or length names its unit with a suffix (spec 6.12.1,
"Position units"):

- `_bytes`: UTF-8 bytes;
- `_chars`: Unicode scalar values (Able `char`, code points);
- `_graphemes`: extended grapheme clusters (UAX #29, see unicode-graphemes.md).

Methods without positions (`split`, `replace`, `contains`, `starts_with`,
`trim`, `repeat`, `split_limit`, ...) have no suffix.

## Chars and numbers

```able
import able.std

fn shift(c: char, by: i64) -> char {
  if !c.is_ascii_alphabetic() { return c }
  first := (if c.is_upper() { 'A' } else { 'a' }).code()
  char.from_code(first + (c.code() - first + by) % 26)!!
}

fn main() -> void {
  print("Uryyb, Jbeyq".map { c => shift(c, 13) })   ## Hello, World
  print('é'.code())                                 ## 233
}
```

`char.from_code(n)` is a `RangeError` for a number that is no code point.
`String.from_bytes(bytes)` makes text from UTF-8, and `text.bytes()` gives it.

## Costs

n is the receiver's length in bytes, m the needle's, k the result's, p the
position reached. The methods work on `java.lang.String` directly.

| Method | Result | Cost |
| --- | --- | --- |
| `len_bytes()` | `i64` | O(n) |
| `len_chars()` | `i64` | O(n) |
| `len_graphemes()` | `i64` | O(n) segmentation |
| `index_of_bytes(needle)` / `last_index_of_bytes` | `?i64` | search + O(p) to add up UTF-8 widths |
| `index_of_chars(needle)` / `last_index_of_chars` | `?i64` | search + O(p) count (O(1) for Latin-1) |
| `index_of_graphemes(needle)` | `?i64` | search + O(p) segmentation |
| `last_index_of_graphemes(needle)` | `?i64` | search + O(n) segmentation, O(n) space |
| `substring_bytes(start, length?)` | `!String` | O(start + k) |
| `substring_chars(start, length?)` | `!String` | O(start + k), O(k) for Latin-1 |
| `substring_graphemes(start, length?)` | `!String` | O(start + k) segmentation |
| `pad_start_chars(width, fill?)` / `pad_end_chars` | `String` | O(n + width) |
| `StringBuilder.with_capacity_bytes(capacity)` | `StringBuilder` | O(capacity) |

Rules shared by every unit:

- An empty needle is found at 0, and by `last_index_of_*` at the length in
  that unit.
- `_graphemes` searches report only matches that start and end on cluster
  boundaries: `"e\u{301}".index_of_graphemes("e")` is nil while
  `index_of_chars` gives 0.
- `substring_*(start, length)` with `length` nil runs to the end. It returns
  `RangeError` when `start` is past the end ("start out of range"), when
  `start + length` is ("range out of bounds") or, for `_bytes`, when either
  end falls inside a code point ("boundary splits a code point").
- A position from `index_of_<unit>` is valid for `substring_<unit>` of the
  same string.

## Renames (2026-12-17)

| Old | New |
| --- | --- |
| `index_of(needle)` (chars) | `index_of_chars`, plus `index_of_bytes`, `index_of_graphemes` |
| `last_index_of(needle)` (chars) | `last_index_of_chars`, plus `_bytes`, `_graphemes` |
| `substring(start: i32, length: ?i32)` (chars), `subString` | `substring_chars(start: i64, length: ?i64)`, plus `_bytes`, `_graphemes` |
| `pad_start(width, fill?)`, `pad_end` (chars) | `pad_start_chars`, `pad_end_chars` |
| `StringBuilder.with_capacity(capacity)` (bytes) | `StringBuilder.with_capacity_bytes` |
