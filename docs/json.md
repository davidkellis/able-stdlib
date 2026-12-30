# JSON (`able.json`)

`json.encode(value)` writes a value as JSON and `json.decode<T>(text)` reads
one back. `json.parse(text)` reads a document of any shape. Each example is a
whole program; what it prints follows it.

## Your own types

Numbers (`Decimal` as well), `bool`, `String`, `char`, `?T`, arrays, maps, `Pair`, `Date`,
`DateTime` and `Uuid` have a JSON form. A struct gets one by saying what its fields are
called:

```able
import able.json
import able.json.{FromJson, JsonObject, JsonValue, ToJson}

struct Address { street: String, city: String }
struct User { id: i64, name: String, active: bool, email: ?String, address: Address, tags: Array String }

impl ToJson for Address {
  fn to_json(self: Self) -> JsonValue { JsonObject.new().with("street", #street).with("city", #city) }
}
impl FromJson for Address {
  fn from_json(json: JsonValue) -> !Address { Address { street: json.string("street")!, city: json.string("city")! } }
}

impl ToJson for User {
  fn to_json(self: Self) -> JsonValue {
    JsonObject.new()
      .with("id", #id)
      .with("name", #name)
      .with("active", #active)
      .with("email", #email)
      .with("address", #address)
      .with("tags", #tags)
  }
}
impl FromJson for User {
  fn from_json(json: JsonValue) -> !User {
    User {
      id: json.integer("id")!,
      name: json.string("name")!,
      active: json.bool("active")!,
      email: json.optional<String>("email")!.value,
      address: json.read<Address>("address")!,
      tags: json.read<Array String>("tags")!
    }
  }
}

fn main() -> !void {
  home := Address { street: "12 St James's Square", city: "London" }
  ada := User { id: 1, name: "Ada", active: true, email: nil, address: home, tags: ["math"] }
  text := json.encode([ada])!
  print(text)
  users := json.decode<Array User>(text)!
  print(users[0]!.address.city)

  broken := text.replace("\"London\"", "7")
  print(json.decode<Array User>(broken) match { case error: Error => error.message(), case _ => "ok" })
}
```

```
[{"id":1,"name":"Ada","active":true,"email":null,"address":{"street":"12 St James's Square","city":"London"},"tags":["math"]}]
London
$[0].address.city: expected a string, got an integer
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

fn describe(value: JsonValue) -> String {
  value match {
    case JsonNull => "nothing",
    case text: String => `the text ${text}`,
    case number: i64 => `the integer ${number}`,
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
  print(doc)
}
```

```
mixed: 4 items
size: the integer 3
the text a
the integer 1
2.5
nothing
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
- Integers are exact at any size: an `i64`, or a `BigInt` beyond it. A number
  with a fraction or an exponent is the nearest `f64`, and one too large for
  an `f64` is an error. Where an integer is asked for, `3.0` and `1e3` count
  as integers.
- A `Decimal` is written with all its digits (`19.90`). Read one with
  `read<Decimal>("price")`, from a number or a string; of a number with a
  fraction the first 15 significant digits are sure, since it was an `f64`.
- Objects keep the order of their keys. For a key that occurs twice the last
  value counts, in the place of the first.
- Two objects are equal regardless of the order of their keys.
- Strings are written as UTF-8; only `"`, `\` and control characters are
  escaped. A float keeps its fraction (`100.0`), so that it reads back as a
  float. `inf` and `NaN` have no JSON form: writing one is an error.
- A map becomes an object. Its keys are `String`, `i32`, `i64`, `Uuid`, or a
  type of yours that implements `DataKey` of `able.encoding.data_path`.
