# Tests (`able.spec`)

A test is a file named `<something>.test.able`; `able test <file or directory>`
runs it. This one is whole:

```able
package halve_test

import able.spec.*

fn halve(n: i64) -> !i64 { if n % 2 == 0 { n // 2 } else { Failure { message: `${n} is odd` } } }

describe("halve") { suite =>
  suite.it("halves even numbers") { _ => expect(halve(4)!).to(eq(2_i64)) }
  suite.it("refuses odd ones") { _ => expect(halve(3)).to(fail_with("3 is odd")) }
}
```

An example's block may use `!`: an error that leaves it fails the example.

## What to expect

`expect(value).to(matcher)`, or `.not_to(matcher)`:

| Values | |
|---|---|
| `eq(other)` | equal by `==`; both sides have the same type |
| `be_nil()` | a `?T` that is absent |
| `be_truthy()`, `be_false()` | a `bool` |
| `be_greater_than(x)`, `be_less_than(x)`, `be_between(low, high)` | anything with an order: numbers, Strings, dates |
| `be_within(delta, target)` | results of float arithmetic |

| Text | |
|---|---|
| `start_with(prefix)`, `end_with(suffix)`, `include_substring(part)` | |
| `match_regex(pattern)` | the pattern matches somewhere in it |
| `eq_string(other)` | like `eq` |

| Arrays | |
|---|---|
| `contain(value)`, `contain_all(values)` | in any order; the array may have others |
| `be_empty_array()` | |

| Errors | |
|---|---|
| `expect(call()!).to(eq(other))` | a `!T` that succeeds |
| `expect(call()).to(fail_with("message"))` | a `!T` that is an error with this message |
| `expect(call()).to(fail_with<OutOfStock>())` | a `!T` that is an error of this type |
| `expect({ => call() }).to(raise_error())` | a block that raises; `raise_error_with_message("...")` |

`fail("message")` fails the example, for a branch that must not be reached.

A matcher of one's own takes both messages and a condition:

```able
package even_test

import able.spec.*

fn be_even() -> CustomMatcher i64 {
  matcher("expected an even number", "expected an odd number") { n => n % 2 == 0 }
}

describe("doubling") { suite =>
  suite.it("gives even numbers") { _ => expect(21_i64 * 2).to(be_even()) }
}
```

## The same test for many rows

`it_each` makes one example of each row, named after it:

```able
package leap_test

import able.spec.*

struct Year { number: i64, leap: bool }

fn is_leap(year: i64) -> bool { year % 4 == 0 && (year % 100 != 0 || year % 400 == 0) }

describe("leap years") { suite =>
  suite.it_each("follow the rule", [
    Year { number: 2024, leap: true },
    Year { number: 1900, leap: false },
    Year { number: 2000, leap: true }
  ]) { row => expect(is_leap(row.number)).to(eq(row.leap)) }
}
```

## Statements about all values

A property holds for every value of a generator (`able.spec.gen`):

```able
package encoding_test

import able.collections.array
import able.encoding.hex
import able.spec.*
import able.spec.gen

struct Sale { city: String, amount: i64 }

describe("hex") { suite =>
  suite.property("decodes what it encoded", gen.array(gen.byte())) { bytes =>
    expect(hex.decode(hex.encode(bytes))!).to(eq(bytes))
  }
}

describe("a sale") { suite =>
  sales := gen.build { from =>
    Sale { city: from.draw(gen.text()), amount: from.draw(gen.int_in(1, 10_000)) }
  }
  suite.property("is never free", sales) { sale => expect(sale.amount).to(be_greater_than(0_i64)) }
}
```

It is tried with 100 values, the awkward ones (0, the largest number, the empty
text, `é`, `💡`) among them. When one fails, simpler values are tried until none
fails any more. A property "is sorted" of `gen.array(gen.int())` reports:

```
expected values to be equal, for [0, -1] (expected [0, -1], got [-1, 0]; ABLE_TEST_SEED=185980417 repeats it)
```

Run `able test` with that environment variable to get the same values again.
`suite.property_opts(name, inputs, PropertyOptions { cases: 5000, seed: nil })`
tries more. Hooks run once for the property, not for each value.

| `able.spec.gen` | |
|---|---|
| `int()`, `int_in(lo, hi)`, `int32()`, `byte()`, `float()`, `float_in(lo, hi)`, `boolean()` | numbers; `hi` is not included |
| `text()`, `text_of("abc")`, `character()` | |
| `array(item)`, `array_sized(item, least, most)`, `hash_map(key, value)`, `pair(a, b)`, `optional(item)` | made of other generators |
| `one_of(values)`, `any_of(generators)`, `constant(value)` | |
| `build { from => ... from.draw(other) ... }` | structs, and values that depend on others |
| `generator.map { ... }`, `generator.filter { ... }` | |

## Files

The parameter of an example's block offers two things. `temp_dir()` is a new
directory that is removed after the example. `match_snapshot(name)` compares a
text with the file `snapshots/<name>` beside the test file:

```able
package page_test

import able.fs
import able.spec.*

describe("the page") { suite =>
  suite.it("is written to disk") { t =>
    file := t.temp_dir() / "page.html"
    fs.write_text(file, "<h1>Tea</h1>\n")!
    expect(fs.read_text(file)!).to(t.match_snapshot("page.html"))
  }
}
```

`ABLE_UPDATE_SNAPSHOTS=1 able test` writes these files. Look at what changed
before you commit them.

## Replacing what other code calls

`replace` lets the code under test call something else than it does in
production, also inside other packages: a fixed clock, a mail that is only
noted. It holds to the end of its block.

```able
package reminder_test

import able.spec.*
import able.time.*

struct Reminder { text: String }
impl Display for Reminder { fn to_string(self: Self) -> String { self.text } }
Shouted = impl Display for Reminder { fn to_string(self: Self) -> String { `${self}!` } }

fn send_mail(text: String) -> void { print(`mailing ${text}`) }
fn remind(what: Reminder) -> void { send_mail(`${SystemTime.now()} ${what}`) }

describe("remind") { suite =>
  suite.it("mails the time and the text") { _ =>
    sent: Array String := []
    replace SystemTime.now with { => SystemTime.unix_epoch() }
    replace send_mail with { text => sent.push(text) }
    replace impl Display for Reminder with Shouted
    remind(Reminder { text: "tea" })
    expect(sent).to(eq(["1970-01-01T00:00:00Z tea!"]))
  }
}
```

- The replacement is a lambda or the name of a function; for `replace impl` it
  is a named implementation. A generic function needs a named one with the
  same signature.
- Inside a replacement the replaced function is the original, as `${self}` is
  above: `replace price with { n => price(n) + 1 }`.
- A task keeps the replacements that held at its `spawn`. Examples that run at
  the same time (`--parallel`) do not see each other's.
- Code that a test loads while it runs (`dyn`, `dynimport`) has its own copies of
  functions, which a replacement does not reach; a warning says so.
- `replace` exists only in test files. The implementations of the language for
  numbers, Strings and arrays, and functions the compiler provides, such as
  `print`, cannot be replaced.

A function that receives its clock or its mailer as a parameter needs none of
this; prefer that in new code.

## Tasks

A test fails when a task that it started fails and nobody asks for the failure:

```able
package mail_test

import able.spec.*

fn send(address: String) -> !void {
  if !address.contains("@") { Failure { message: `bad address: ${address}` } }
}
fn order(address: String) -> String { spawn send(address); "ordered" }

describe("an order") { suite =>
  suite.it("is confirmed") { _ => expect(order("ann@example.org")).to(eq("ordered")) }

  suite.it("needs an address") { _ =>
    sent := spawn send("ann")
    expect(sent.value() match { case e: Error => e.message(), case _ => "sent" }).to(eq("bad address: ann"))
  }
}
```

With `order("ann")`, the first test would fail with `Unhandled error in a task: bad
address: ann` and the place of the `spawn`. When a test ends, `able test` waits for
the tasks that it started, for at most one second; stop what runs forever, such as
a server, at the end of the test or in `after_each`. A test that expects a failure
asks the task for it, as above, or takes it with `on_task_failure`.

## Before, after, and choosing tests

```able
package cart_test

import able.collections.array
import able.spec.*

describe("a cart") { suite =>
  cart: Array String := []
  suite.before_each { _ => cart.clear() }

  suite.it("starts empty") { _ => expect(cart).to(be_empty_array()) }

  suite.context("with something in it") { filled =>
    filled.before_each { _ => cart.push("tea") }
    filled.it("holds it") { _ => expect(cart).to(eq(["tea"])) }
    filled.it_tags("holds more", ["slow"]) { _ =>
      cart.push("mug")
      expect(cart).to(contain_all(["mug", "tea"]))
    }
  }

  suite.it_skip("remembers it tomorrow") { _ => expect(1).to(eq(2)) }
}
```

`before_each`, `after_each`, `before_all` and `after_all` of a block also hold for
the blocks inside it. `it_only` runs nothing but itself, `it_skip` everything but
itself.

`able test` runs all tests below the current directory. `--name TEXT`, `--tag TAG`
and their opposites `--exclude-...` choose; `--fail-fast` stops at the first
failure; `--shuffle` finds tests that depend on each other; `--parallel N` runs
several at once. `able test --help` lists the rest.

A run without any test fails (exit status 3), so a misspelled folder or filter
does not look like success. `--allow-empty` is for projects that have no tests yet.
