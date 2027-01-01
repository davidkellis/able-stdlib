# JSON (`able.json`)

`json.encode(value)` writes a value as JSON and `json.decode<T>(text)` reads
one back. `json.parse(text)` reads a document of any shape. Each example is a
whole program; what it prints follows it.

## Your own types

Numbers (`Decimal` as well), `bool`, `String`, `char`, `?T`, arrays, maps, `Pair`, `Date`,
`DateTime` and `Uuid` have a JSON form. A struct gets one with `derive`: an
object with a key for each field.

```able
import able.json
import able.json.{FromJson, ToJson}
import able.text.string

struct Address { street: String, city: String }
struct User { id: i64, name: String, active: bool, email: ?String, address: Address, tags: Array String }
derive ToJson, FromJson for Address
derive ToJson, FromJson for User

fn main() -> !void {
  home := Address { street: "12 St James's Square", city: "London" }
  ada := User { id: 1, name: "Ada", active: true, email: nil, address: home, tags: ["math"] }
  text := json.encode([ada])!
  print(text)
  users := json.decode<Array User>(text)!
  print(users[0]!.address.city)

  broken := text.replace("\"London\"", "7")
  print(json.decode<Array User>(broken) match { case error: Error => error.message(), case _ => "ok" })
  short := "{\"id\": 2, \"name\": \"Bob\", \"active\": false, \"address\": {\"street\": \"1 Main\", \"city\": \"Oslo\"}, \"tags\": []}"
  print(json.decode<User>(short)!.email == nil)
}
```

```
[{"id":1,"name":"Ada","active":true,"email":null,"address":{"street":"12 St James's Square","city":"London"},"tags":["math"]}]
London
$[0].address.city: expected a string, got an integer
true
```

A key that is missing or `null` is nil for a field of type `?T`, and an error
for any other. Keys without a field are ignored.

Write the two implementations by hand when the document looks different from
the struct, for example because its keys have other names, or for a union:

```able
import able.json
import able.json.{FromJson, JsonObject, JsonValue, ToJson, mismatch}

struct Point { x: f64, y: f64 }

impl ToJson for Point {
  fn to_json(self: Self) -> JsonValue { JsonObject.new().with("lon", #x).with("lat", #y) }
}
impl FromJson for Point {
  fn from_json(json: JsonValue) -> !Point { Point { x: json.number("lon")!, y: json.number("lat")! } }
}

struct Circle { center: Point, radius: f64 }
struct Path { points: Array Point }
derive ToJson, FromJson for Circle
derive ToJson, FromJson for Path

union Shape = Circle | Path

impl ToJson for Shape {
  fn to_json(self: Self) -> JsonValue {
    self match {
      case circle: Circle => JsonObject.new().with("kind", "circle").with("shape", circle),
      case path: Path => JsonObject.new().with("kind", "path").with("shape", path)
    }
  }
}
impl FromJson for Shape {
  fn from_json(json: JsonValue) -> !Shape {
    json.string("kind")! match {
      case "circle" => json.read<Circle>("shape")!,
      case "path" => json.read<Path>("shape")!,
      case _ => mismatch("a circle or a path", json)
    }
  }
}

fn main() -> !void {
  shapes: Array Shape := [Circle { center: Point { x: 1.0, y: 2.0 }, radius: 0.5 }, Path { points: [] }]
  text := json.encode(shapes)!
  print(text)
  print(json.decode<Array Shape>(text)!.len())
}
```

```
[{"kind":"circle","shape":{"center":{"lon":1.0,"lat":2.0},"radius":0.5}},{"kind":"path","shape":{"points":[]}}]
2
```

A `from_json` names only its own fields; the path in an error is completed on
the way out. It may return errors of its own type as well, which become the
`cause` of the JsonError. `json.encode_pretty` indents by two spaces.

## Documents of any shape

`json.parse` gives a `JsonValue`. The accessors `string`, `integer`,
`number`, `bool`, `array`, `object` and `read<T>` take a key, an index, or an
array of them, and each returns an error for a value that is missing or of
another type:

```able
import able.json

fn main() -> !void {
  doc := json.parse("{\"users\": [{\"name\": \"Ada\", \"age\": \"36\"}], \"port\": null}")!
  print(doc.string(["users", 0, "name"])!)
  for user in doc.array("users")! { print(user) }

  print(doc.integer_or("port", 8080)!)
  print(doc.get("host") == nil)

  print(doc.integer(["users", 0, "age"]) match { case error: Error => error.message(), case n: i64 => `${n}` })
  print(doc.string(["users", 1, "name"]) match { case error: Error => error.message(), case text: String => text })
  print(json.parse("{\"a\": 1,\n \"b\": tru}") match { case error: Error => error.message(), case _ => "ok" })
}
```

```
Ada
{"name":"Ada","age":"36"}
8080
true
$.users[0].age: expected an integer, got a string
$.users[1].name: missing
JSON line 2, column 7: expected a value, got "t"
```

`string_or`, `integer_or`, `number_or` and `bool_or` take a fallback for a
value that is missing or `null`, and still refuse one of another type.
`optional<T>(...)!.value` gives nil instead.

A `JsonValue` is a union of `JsonNull`, `bool`, `i64`, `BigInt`, `f64`,
`Decimal`, `String`, `JsonArray` and `JsonObject`, to match on or to build:

```able
import able.json
import able.json.{JsonArray, JsonNull, JsonObject, JsonValue}
import able.numbers.decimal.{Decimal}

fn describe(value: JsonValue) -> String {
  value match {
    case JsonNull => "nothing",
    case text: String => `the text ${text}`,
    case number: i64 => `the integer ${number}`,
    case number: f64 => `the number ${number}`,
    case number: Decimal => `the number ${number}, with more digits than an f64 has`,
    case list: JsonArray => `${list.len()} items`,
    case object: JsonObject => `an object of ${object.len()}`,
    case _ => `${value}`
  }
}

fn main() -> !void {
  mixed: Array JsonValue := ["a", 1, 2.5, JsonNull]
  doc := JsonObject.new().with("mixed", mixed).with("size", 3)
  for { key, value } in doc { print(`${key}: ${describe(value)}`) }
  for value in mixed { print(describe(value)) }
  print(describe(json.parse("12345678901234567.89")!))
  print(doc)
}
```

```
mixed: 4 items
size: the integer 3
the text a
the integer 1
the number 2.5
nothing
the number 12345678901234567.89, with more digits than an f64 has
{"mixed":["a",1,2.5,null],"size":3}
```

## Large inputs

A `JsonReader` takes any `io.Reader` and holds one value in memory at a time:
the elements of an array, which may be deep inside a document, or the lines
of a JSON Lines text. `json.write_lines` writes the latter:

```able
import able.io.{BytesReader, BytesWriter}
import able.json
import able.json.{JsonReader}

fn main() -> !void {
  source := BytesReader.from_string("{\"version\": 2, \"data\": {\"rows\": [[1, 2], [3], []]}}")
  for row in JsonReader.of_array(source, ["data", "rows"]).values<Array i64>() { print(row.len()) }

  lines := JsonReader.of_lines(BytesReader.from_string("1\n2 x\n3\n"))
  loop {
    lines.read<i64>() match {
      case nil => { break },
      case error: Error => print(error.message()),
      case number: i64 => print(number)
    }
  }

  sink := BytesWriter.new()
  rows: Array (Array i64) := [[1, 2], [3]]
  json.write_lines(sink, rows)!
  print(sink.text()!)
}
```

```
2
1
0
1
JSON line 2, column 3: expected the end of the text, got "x"
3
[1,2]
[3]
```

`values<T>()` raises on an error; `read<T>()` returns it, and `read_value()`
leaves the value as it is. For a file:
`JsonReader.of_lines(io.Stream.new(fs.open(path, fs.read_only())!))`.

## What is accepted and written

- Parsing is strict RFC 8259: no comments, trailing commas, `NaN` or leading
  zeros, and at most 512 arrays and objects inside each other. A byte order
  mark at the start is skipped. Half of a surrogate pair is an error.
- No digits are lost. An integer is an `i64`, or a `BigInt` beyond it. A number
  with a fraction or an exponent is an `f64` when that prints with the same
  digits, and a `Decimal` when it has more digits than an `f64` keeps. An `f64`
  keeps any 15 digits, and whatever was written from an `f64` in its shortest
  form. `0.10000000000000001`, which C prints with `%.17g`, becomes a `Decimal`.
- A number too large for an `f64`, or with an exponent below -400, is an error.
- `number("price")` and `read<f64>("price")` give the nearest `f64` whichever it
  is, and `read<Decimal>("price")` all digits, from a number or a string. Only
  zeros at the end may go: `19.90` can become `19.9`, while `"19.90"` keeps them.
  Where an integer is asked for, `3.0` and `1e3` count as integers.
- A `match` that handles `f64` needs a case for `Decimal` as well. The two are
  never equal as `JsonValue`s.
- A `Decimal` is written with all its digits (`19.90`).
- Objects keep the order of their keys. For a key that occurs twice the last
  value counts, in the place of the first.
- Two objects are equal regardless of the order of their keys.
- Strings are written as UTF-8; only `"`, `\` and control characters are
  escaped. A float keeps its fraction (`100.0`), so that it reads back as a
  float. `inf` and `NaN` have no JSON form: writing one is an error.
- A map becomes an object. Its keys are `String`, `i32`, `i64`, `Uuid`, or a
  type of yours that implements `DataKey` of `able.encoding.data_path`.
