# Able Standard Library

The standard library for the [Able programming language](https://github.com/davidkellis/able).

## Installation

Add to your project's `package.yml`:

```yaml
dependencies:
  able: "0.1.0"
```

Then run:

```
able deps install
```

Or, if you don't have a manifest, run `able setup` to install the stdlib globally.

## The library in one minute

```able
import able.fs
import able.io.temp
import able.std

struct Sale { city: String, amount: f64 }

## The Sale that "Oslo 12.50" describes, or the error that keeps it from one.
fn parse_sale(line: String) -> !Sale {
  words := line.split(" ")
  Sale { city: words[0]!, amount: f64.parse(words[1]!)! }
}

fn main() -> !void {
  temp.with_dir { dir =>
    file := dir / "sales.txt"
    fs.write_text(file, "Oslo 12.50\nRome 1200\nOslo 7.25\n")!

    sales := fs.read_lines(file)!.try_map { line => parse_sale(line) }!
    for { key::city, value::group } in sales.group_by { sale => sale.city }.sorted_by { entry => entry.key } {
      total := group.map { sale => sale.amount }.sum()
      print(`${city.pad_end_chars(6)}${total.format("%,10.2f")}`)
    }
  }
}
```

- `import able.std` gives strings, arrays, maps, sets, ranges and numbers their everyday
  methods in one line. A file that needs only one of them can import that
  package itself (`import able.text.string`).
- What can fail returns `!T`: pass the error on with `!`, or handle it with
  `or` and `match`. What can be absent is `?T`. A mistake in the program
  itself (a negative repeat count) raises.
- `Failure { message: "no such city" }` is an error that is only a text. Write
  a struct of your own with `impl Error` when callers should tell your errors
  apart.
- Collections, ranges and iterators share one vocabulary (`fold`, `group_by`,
  `max_by`, `sorted_by`, `try_map`, ...). `xs.lazy()` chains `map`, `filter`
  and the others without building the steps in between.
- A path parameter takes a `Path` or a `String`; `dir / "name"` joins.
- `with_...` functions close or remove what they open when their block ends.

[examples](examples) has thirty-two small programs, from a word count to a web
crawler; each ends with what it prints. `able run examples/todo.able` runs one.

## Imports

`import able.fs` gives the module (`fs.read_text(...)`), `import
able.fs.{File}` a name from it; a program that wants both writes both lines.
Methods that the library adds to built-in types come with their module, so
import it to call them:

| To call methods of | import |
|---|---|
| an array (`map`, `sort`, `zip`, ...) | `able.collections.array` |
| a range (`map`, `filter`, `filter_map`, `flat_map`) | `able.collections.ranges` |
| a `HashMap` or `#{...}` (`get`, `update`, ...) | `able.collections.hash_map` |
| a `String` or `char` (`split`, `trim`, `is_digit`, ...) | `able.text.string` |
| a number: `i64.parse`, `f64.parse` | `able.numbers.parse` |
| a number: `format("%,.2f")`, `format_fixed` | `able.text.format` |

What every iterable has (`fold`, `sum`, `max_by`, `sorted_by`, `lazy`, ...)
needs no import. [docs/collections.md](docs/collections.md) says which is which.

`xs.clone()` gives you your own copy, items included; `xs.clone_shallow()` a new
collection with the same items.

## Modules

| Module | What is in it | More |
|---|---|---|
| `core.interfaces`, `core.errors` | `Display`, `Eq`, `Ord`, `Hash`, `Clone`, `Default`, the operators, `Error`; the standard errors | |
| `core.iteration` | `Iterator`, `Iterable`, `Enumerable`, `Pair` | [collections](docs/collections.md) |
| `core.options` | methods on `?T` and `!T` | |
| `collections.*` | `array`, `ranges`, `hash_map`, `hash_set`, `deque`, `queue`, `heap`, `linked_list`, `bit_set`, `tree_map`, `tree_set`, `ordered_map`, `lru_cache`, `counter`, `union_find`, `lazy_seq`; persistent `vector`, `list`, `persistent_map` (and `PersistentSet`), `persistent_queue`, `persistent_sorted_map`, `persistent_sorted_set` | [collections](docs/collections.md) |
| `text.string` | search, trim, case, split, wrap, pad; chars and graphemes are named | [strings](docs/strings.md) |
| `text.format` | numbers as text: digits, padding, bases, `1,234.50` | |
| `text.html`, `text.template` | escaping; templates that write each value as its place in the page needs | [html](docs/html.md) |
| `text.regex` | regular expressions in linear time, named groups, replacement | [regex](docs/regex.md) |
| `numbers.*` | exact decimals for money (`decimal`), `bigint`, `biguint`, `rational`; `parse`, `float`, `bounds` | [numbers](docs/numbers.md) |
| `math.stats` | mean, median, quantiles, deviation, correlation, linear fit, histogram | [numbers](docs/numbers.md) |
| `math`, `random` | functions and constants; a seedable generator with `int_in`, `shuffle`, `choose` | |
| `fs`, `fs.watch`, `io.path`, `io.temp`, `io.glob` | files, directories, their changes, paths, temporary files, patterns | [files](docs/files.md), [glob](docs/glob.md) |
| `io` | `Reader`, `Writer`, buffering, the standard streams | |
| `os`, `os.signals`, `process`, `term` | arguments, environment and directories; Ctrl-C and `kill`; other programs; the terminal | [process](docs/process.md) |
| `cli`, `log` | options and subcommands with help; structured logging | [cli](docs/cli.md), [log](docs/log.md) |
| `time`, `time.zone` | `Date`, `DateTime`, `Duration`, `Instant`, `SystemTime`, ISO 8601, patterns such as `%d/%m/%Y`, `sleep`; time zones | [time](docs/time.md) |
| | `derive` for the types of the library, and rules of your own | [deriving](docs/deriving.md) |
| `json` | JSON values, your own types, streams, JSON Lines | [json](docs/json.md) |
| `encoding.*` | `csv`, `toml`, `binary`, `base32`, `base64`, `hex`, `url` | [encoding](docs/encoding.md) |
| `encoding.xml`, `net.mime` | XML trees and streams with namespaces; media types by extension | [xml](docs/xml.md) |
| `compress.*` | `gzip`, `zlib`, `deflate`, `zip` | [compress](docs/compress.md) |
| `crypto.*`, `hash.crc32`, `uuid` | passwords, encryption, signatures, digests, HMAC, secure random bytes; checksums; UUIDs v4 and v7 | [crypto](docs/crypto.md) |
| `net`, `net.tls`, `net.url`, `net.http`, `net.websocket` | addresses, TCP, UDP; encrypted connections; URLs; an HTTP server, router and client; messages both ways | [net](docs/net.md), [http](docs/http.md) |
| `sql` | SQLite files and PostgreSQL servers: rows, transactions, a pool of connections | [sql](docs/sql.md) |
| `concurrency` | `Channel`, `Mutex`, `with_tasks`, `parallel_map`, `retry`, `with_timeout`, `RateLimiter`, semaphores, atomics | [concurrency](docs/concurrency.md) |
| `spec` | `describe`, `it` and `expect` for `able test`; tables, properties of generated values, snapshots | [testing](docs/testing.md) |

## License

EPL-2.0
