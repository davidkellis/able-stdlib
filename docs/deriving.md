# Deriving, and rules of your own

`derive Eq, Hash for Point` writes the implementations that say only "do it for
each field". The language brings `PartialEq`, `Eq`, `Hash`, `Clone`, `Default`,
`PartialOrd` and `Ord`. The library adds:

| Interface | A derived struct | More |
| --- | --- | --- |
| `able.json.ToJson`, `FromJson` | an object with a key for each field | [json](json.md) |
| `able.encoding.toml.ToToml`, `FromToml` | a table with a key for each field | [encoding](encoding.md) |
| `able.sql.FromRow` | a row with a column for each field | [sql](sql.md) |
| `able.net.http.FromForm` | a form or a query with these fields | [http](http.md) |

For an interface of yours you say once how a struct implements it, beside the
interface. Each example is a whole program; what it prints follows it.

## A rule

```able
import able.text.string

## What can stand in a log line.
interface ToLog for T { fn to_log(self: Self) -> String }
impl ToLog for i64 { fn to_log(self: Self) -> String { `${self}` } }
impl ToLog for String { fn to_log(self: Self) -> String { quoted(self) } }

private fn quoted(text: String) -> String { `"${text}"` }

derive rule ToLog for struct T {
  fn to_log(self: Self) -> String {
    parts: Array String := []
    each field in T { parts.push(`${field.name}=${field.value.to_log()}`) }
    `(${parts.join(" ")})`
  }
}

struct User { id: i64, name: String }
struct Login { user: User, host: String }
derive ToLog for User
derive ToLog for Login

fn main() { print(Login { user: User { id: 1, name: "Ada" }, host: "local" }.to_log()) }
```

```
(user=(id=1 name="Ada") host="local")
```

`T` is the struct for which somebody writes `derive ToLog for ...`. The block of
`each field in T` is written once for each field, with the field in the place of
`field.name`, `field.value` and `field.Type`. The names in a rule are those of
your package, so it may use its private functions; a user imports the interface
and nothing else.

## Making a value

`T { each field => ... }` makes the struct. `field.Type` stands for the type of
the field wherever a type may stand:

```able
interface FromWords for T { fn from_words(words: Array String) -> !Self }

## What one word can be read as.
interface Word for T { fn from_word(word: ?String) -> !Self }
impl Word for String {
  fn from_word(word: ?String) -> !String { word match { case nil => RangeError { message: "a word is missing" }, case text: String => text } }
}
impl Word for ?T where T: Word {
  fn from_word(word: ?String) -> !(?T) { if word == nil { nil } else { T.from_word(word) } }
}

derive rule FromWords for struct T where each field: Word {
  fn from_words(words: Array String) -> !T {
    next := 0_i64
    T {
      each field => do {
        next = next + 1
        field.Type.from_word(words.get(next - 1)) match {
          case error: Error => { return error },
          case value: field.Type => value
        }
      }
    }
  }
}

struct Name { first: String, last: String, title: ?String }
derive FromWords for Name

fn main() -> !void {
  name := Name.from_words(["Ada", "Lovelace"])!
  print(`${name.last}, ${name.first}, ${name.title == nil}`)
  print(Name.from_words(["Ada"]) match { case error: Error => error.message(), case _ => "ok" })
}
```

```
Lovelace, Ada, true
a word is missing
```

`where each field: Word` says what a field must implement; without it that is
the interface of the rule. Take the value of a `!field.Type` with `match` as
above. `!` returns nil as well as errors, and for a field of type `?T` nil is a
value like any other: such a rule would fail at the derives with a `?T` in them.

## What a user sees

A field that does not fit is an error at the `derive`, which names it:

    cannot derive ToLog for Session: field 'socket' of type Socket does not implement ToLog

A mistake in the rule itself is an error at the rule, also when nobody derives
it. A rule is for structs; for a union the user writes the implementation. A
rule that uses `field.name` is not for structs without names
(`struct Pair { i64, i64 }`). The specification has all of it, in §10.2.7.
