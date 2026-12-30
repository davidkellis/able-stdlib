# Tests (`able.spec`)

A test is a file named `<something>.test.able`; `able test <file or directory>`
runs it. This one is whole:

```able
package halve_test

import able.spec.*

fn halve(n: i64) -> !i64 { if n % 2 == 0 { n // 2 } else { RangeError { message: `${n} is odd` } } }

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
