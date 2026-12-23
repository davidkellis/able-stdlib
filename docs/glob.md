# Glob patterns (`able.io.glob`)

`Glob.parse` turns a pattern into a value that matches paths and finds files.

```able
import able.io.glob.{Glob}

fn main() -> !void {
  sources := Glob.parse("src/io/**/*.{able,md}")!
  print(sources.matches("src/io/path.able"))
  print(sources.matches("src/io/old/notes.txt"))
  for file in sources.walk(".")! { print(file.to_string()) }
}
```

With `src/io/path.able`, `src/io/deep/a.md`, `src/io/deep/b.txt` and
`src/x.able` in the current directory this prints

```
true
false
src/io/deep/a.md
src/io/path.able
```

| Pattern | Matches |
| --- | --- |
| `*` | any run of characters within one name |
| `?` | one character |
| `[abc]`, `[a-z]`, `[!a-z]` | one character from, or not from, a set |
| `**` as a whole segment | any number of directories, or none; at the end, everything below |
| `{able,md}`, `{src,tests/unit}`, `a{,.bak}` | each alternative; they may nest, be empty or contain `/` |
| `\*` | the character itself |

- A pattern matches the whole path, and case matters. `matches` takes a
  `Path` or a String and never touches the file system.
- Wildcards skip names that start with `.`, as in shells: write `.*` or
  `.github/**`, or use `Glob.with_options(pattern, GlobOptions { match_hidden:
  true })`.
- `walk(root)` returns an iterator of `Path`s to files (and links to files)
  that start with `root`. It lists only directories in which a match is
  possible and does not follow links to directories. An absolute pattern
  ignores `root`.
- A directory that cannot be listed raises its `IOError` while iterating;
  `walk(root)!.ignore_errors()` skips it.
- A malformed pattern is a `GlobError`: `invalid glob pattern "a/[b": unclosed [`.
