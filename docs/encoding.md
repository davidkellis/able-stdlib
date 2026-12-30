# Data formats (`able.encoding`)

Each example is a whole program.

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

`toml.parse` turns a TOML 1.0 document into a `TomlTable`. The typed
accessors `string`, `integer`, `number`, `bool`, `datetime`, `array` and
`table` (and `tables` for `[[name]]` sections) return an error for a missing or mistyped value; arrays have the same
ones, by index. `string_or`, `integer_or`, `number_or` and `bool_or` take a
fallback for a missing key and still refuse a mistyped value:

```able
import able.encoding.toml

fn main() -> !void {
  text := "name = \"demo\"\nreleased = 2026-12-23T09:00:00+01:00\n\n[server]\nhost = \"localhost\"\nports = [8000, 8001]\n"
  doc := toml.parse(text)!
  server := doc.table("server")!
  print(`${doc.string("name")!}, ${doc.datetime("released")!}`)
  print(`${server.string("host")!}:${server.array("ports")!.integer(0)!}`)

  timeout := server.number_or("timeout", 2.5)!
  print(`timeout ${timeout}`)

  print(server.integer("host") match { case error: Error => error.message(), case n: i64 => `${n}` })
  print(toml.parse("a = 1\nb = tru") match { case error: Error => error.message(), case _ => "" })
}
```

The last two lines print `TOML: key "host" is a string, expected an integer`
and `TOML line 2, column 5: invalid value "tru"`.

`table.get(key)` returns the raw `?TomlValue`, a union to match on. The date
and time types are `TomlOffsetDateTime` (an instant, as a UTC
`able.time.DateTime`, plus the written offset), `TomlLocalDateTime`,
`TomlLocalDate` and `TomlLocalTime`:

```able
import able.encoding.toml
import able.encoding.toml.{TomlLocalDate, TomlTable}

fn main() -> !void {
  owner := TomlTable.new()
  owner.set("name", "Ada")
  owner.set("born", TomlLocalDate { year: 1815, month: 12, day: 10 })
  doc := TomlTable.new()
  doc.set("owner", owner)
  doc.set("version", 1)
  print(toml.stringify(doc)!)

  owner.get("born") match {
    case TomlLocalDate { year, month, day } => print(`${day}/${month}/${year}`),
    case _ => print("no birthday")
  }
}
```

`set` takes strings, numbers, bools, date-times, arrays of them, and any type
that implements `ToToml`, so an `Array Todo` is written with one
`doc.set("todo", todos)`.

`stringify` writes plain values before tables, since they would otherwise
fall into the table above them, and does not keep comments or layout.
