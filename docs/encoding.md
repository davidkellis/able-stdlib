# Data formats (`able.encoding`)

Each example is a whole program. JSON has [a page of its own](json.md).

## CSV (`able.encoding.csv`)

`csv.parse_with_header` reads a text whose first row names the columns:

```able
import able.encoding.csv

fn main() -> !void {
  text := "name,born\r\n\"Lovelace, Ada\",1815\r\nAlan Turing,1912\r\n"
  table := csv.parse_with_header(text)!
  for row in table.rows {
    print(`${row["name"]!} was born in ${row["born"]!}`)
  }
}
```

A field is a String; convert it with `numbers.parse`, as the next example does.
`row["name"]` is a `CsvError` when there is no such column, `row[0]` is the
first field, and `row.fields` has them all. `csv.parse(text, options)` reads
other forms: without options there is no header, the separator is a comma and
spaces are kept.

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
    cents := i32.parse(row["price"]!)! * 100
    writer.write_row([row["item"]!, `${cents}`])!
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
Your own types take part with `ToToml` and `FromToml`. A derived one is a table
with a key for each field. TOML has no null, so the key of a `?T` that is nil is
left out, and may be missing. Other keys than the names of the fields stand in
braces: `derive ToToml for Server { max_clients: "max-clients" }`. [JSON](json.md) shows when to write them by hand.

A union is derived by the rule that [JSON](json.md#unions) has: `{ Circle = { r = 1.0 } }`,
`"Hidden"`, or `{ type = "circle", r = 1.0 }` with `with field "type"`.

```able
import able.encoding.toml
import able.encoding.toml.{FromToml, ToToml, TomlLocalDate, TomlTable}

struct Person { name: String, born: TomlLocalDate }
derive ToToml, FromToml for Person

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

## Binary data (`able.encoding.binary`)

`BinaryWriter` and `BinaryReader` write and read numbers in a stream, any
`io.Writer` and `io.Reader`. The byte order is given once, and the type of
each number says how many bytes it has: every integer of up to 64 bits,
`f32` and `f64`.

```able
import able.encoding.binary.{BigEndian, BinaryReader, BinaryWriter}
import able.encoding.hex
import able.io.{BytesReader, BytesWriter, decode_utf8, string_to_bytes}

struct Portion { name: String, grams: f32 }

fn main() -> !void {
  sink := BytesWriter.new()
  writer := BinaryWriter.new(sink, BigEndian)
  for { name, grams } in [Portion { name: "tea", grams: 2.5 }, Portion { name: "sugar", grams: 4.0 }] {
    text := string_to_bytes(name)
    writer.write_varint(text.len() as u64)!
    writer.write_bytes(text)!
    writer.write(grams)!
  }
  writer.flush()!
  print(hex.encode(sink.to_bytes()))

  reader := BinaryReader.new(BytesReader.new(sink.to_bytes()), BigEndian)
  while !reader.at_end()! {
    name := decode_utf8(reader.read_bytes(reader.read_varint()! as i64)!)!
    print(`${name}: ${reader.read<f32>()!} g`)
  }
}
```

```
037465614020000005737567617240800000
tea: 2.5 g
sugar: 4.0 g
```

Data that ends too soon is an `IOError` of kind `EOF`. The reader asks its
source for no more bytes than it needs, so wrap a file in a `BufferedReader`;
the writer gathers its bytes until `flush`. Varints are unsigned LEB128, and
`read_signed_varint` the zigzag form, both as in Protocol Buffers.

For an array in memory there are functions that take a place:

```able
import able.encoding.binary.{LittleEndian, append, read_at, write_at}

fn main() -> !void {
  packet: Array u8 := []
  append(packet, 0_u16, LittleEndian)
  append(packet, -1.5, LittleEndian)
  write_at(packet, 0, packet.len() as u16, LittleEndian)!
  print(packet)
  print(read_at<f64>(packet, 2, LittleEndian)!)
  print(read_at<u32>(packet, 8, LittleEndian) match { case error: Error => error.message(), case n: u32 => `${n}` })
}
```

```
[10, 0, 0, 0, 0, 0, 0, 0, 248, 191]
-1.5
4 bytes at offset 8 are not inside an array of 10
```

## Base32 (`able.encoding.base32`)

For keys that people type. `decode` takes either case, with or without
padding, and refuses everything else with a `DecodeError`; `encode_hex` and
`decode_hex` use the alphabet whose texts sort as the bytes do. `base64` and
`hex` work the same way.

```able
import able.encoding.base32
import able.encoding.hex

fn main() -> !void {
  secret := hex.decode("48656c6c6f21deadbeef")!
  print(base32.encode_unpadded(secret))
  print(base32.decode("jbswy3dpehpk3pxp")! == secret)
  print(base32.decode("jbsw y3dp") match { case error: Error => error.message(), case _ => "fine" })
}
```

```
JBSWY3DPEHPK3PXP
true
illegal base32 data at input byte 4
```
