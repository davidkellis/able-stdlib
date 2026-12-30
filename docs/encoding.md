# Data formats (`able.encoding`)

Each example is a whole program. JSON has [a page of its own](json.md).

## CSV (`able.encoding.csv`)

`csv.parse` reads a whole text. With `header: true` the first row names the
columns:

```able
import able.encoding.csv
import able.encoding.csv.{CsvOptions}

fn main() -> !void {
  text := "name,born\r\n\"Lovelace, Ada\",1815\r\nAlan Turing,1912\r\n"
  table := csv.parse(text, CsvOptions { ...CsvOptions.default(), header: true })!
  for row in table.rows {
    print(`${row.field("name")!} was born in ${row.field("born")!}`)
  }
}
```

A row is an array of strings (`row.fields`, `row.get(0) -> ?String`); convert
with `numbers.parse`, as the next example does. Without options there is
no header, the separator is a comma and spaces are kept.

Files that do not fit in memory are read a row at a time, from any
`io.Reader`, and written to any `io.Writer`:

```able
import able.encoding.csv.{CsvOptions, CsvReader, CsvWriter}
import able.io.{BytesReader, BytesWriter}
import able.numbers.parse

fn main() -> !void {
  source := BytesReader.from_string("item;price\npen;3\ninkwell;12\n")
  sink := BytesWriter.new()

  semicolons := CsvOptions { ...CsvOptions.default(), header: true, separator: ';' }
  reader := CsvReader.new(source, semicolons)
  writer := CsvWriter.new(sink)
  writer.write_row(["item", "cents"])!
  for row in reader.rows() {
    cents := i32.parse(row.field("price")!)! * 100
    writer.write_row([row.field("item")!, `${cents}`])!
  }
  writer.flush()!
  print(sink.text()!)
}
```

`reader.rows()` raises on malformed input; `reader.read_row() -> !(?CsvRow)`
returns the error instead. A `CsvError` has `reason`, `line` and `column`:
`CSV line 2, column 4: a quote in an unquoted field`.

Reading is strict. Every row must have as many fields as the first unless
`flexible` is on, quotes may only surround a whole field, and empty lines are
skipped. `trim` drops spaces and tabs around fields. Writing quotes only the
fields that need it and ends rows with CRLF, as RFC 4180 asks; set `newline:
"\n"` for LF.

## TOML (`able.encoding.toml`)

`toml.parse` turns a TOML 1.0 document into a `TomlTable`. It is read like
JSON: the accessors `string`, `integer`, `number`, `bool`, `datetime`,
`array`, `table` and `read<T>` take a key, an index, or an array of them, and
return an error for a missing or mistyped value. `string_or`, `integer_or`,
`number_or` and `bool_or` take a fallback for a missing value and still
refuse a mistyped one:

```able
import able.encoding.toml

fn main() -> !void {
  text := "name = \"demo\"\nreleased = 2026-12-23T09:00:00+01:00\n\n[server]\nhost = \"localhost\"\nports = [8000, 8001]\n"
  doc := toml.parse(text)!
  print(`${doc.string("name")!}, ${doc.datetime("released")!}`)
  print(`${doc.string(["server", "host"])!}:${doc.integer(["server", "ports", 0])!}`)
  print(doc.read<Array i64>(["server", "ports"])!)
  print(doc.number_or(["server", "timeout"], 2.5)!)

  print(doc.integer(["server", "host"]) match { case error: Error => error.message(), case n: i64 => `${n}` })
  print(toml.parse("a = 1\nb = tru") match { case error: Error => error.message(), case _ => "" })
}
```

```
demo, 2026-12-23T08:00:00Z
localhost:8000
[8000, 8001]
2.5
$.server.host: expected an integer, got a string
TOML line 2, column 5: invalid value "tru"
```

`doc.get(at)` returns the raw `?TomlValue`, a union of `bool`, `i64`, `f64`,
`String`, `TomlArray`, `TomlTable` and the date and time types to match on:
`TomlOffsetDateTime` (an instant, as a UTC `able.time.DateTime`, plus the
written offset), `TomlLocalDateTime`, `TomlLocalDate` and `TomlLocalTime`.

`toml.encode` writes a table, and `toml.decode<T>` reads a document as a T.
Your own types take part with `ToToml` and `FromToml`:

```able
import able.encoding.toml
import able.encoding.toml.{FromToml, ToToml, TomlLocalDate, TomlTable, TomlValue}

struct Person { name: String, born: TomlLocalDate }

impl ToToml for Person {
  fn to_toml(self: Self) -> TomlValue { TomlTable.new().with("name", #name).with("born", #born) }
}
impl FromToml for Person {
  fn from_toml(toml: TomlValue) -> !Person {
    Person { name: toml.string("name")!, born: toml.read<TomlLocalDate>("born")! }
  }
}

fn main() -> !void {
  ada := Person { name: "Ada", born: TomlLocalDate { year: 1815, month: 12, day: 10 } }
  alan := Person { name: "Alan", born: TomlLocalDate { year: 1912, month: 6, day: 23 } }
  text := toml.encode(TomlTable.new().with("version", 1).with("people", [ada, alan]))!
  print(text)
  for person in toml.parse(text)!.read<Array Person>("people")! { print(`${person.name} ${person.born.year}`) }
}
```

```
version = 1

[[people]]
name = "Ada"
born = 1815-12-10

[[people]]
name = "Alan"
born = 1912-06-23

Ada 1815
Alan 1912
```

`encode` writes plain values before tables, since they would otherwise fall
into the table above them, and does not keep comments or layout. TOML has no
null: leave out the key of a field that is nil.
