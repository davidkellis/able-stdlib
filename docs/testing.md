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

| The code under test | expect |
|---|---|
| returns a value | `expect(value).to(eq(other))`; both sides have the same type |
| returns `!T` and succeeds | `expect(call()!).to(eq(other))` |
| returns `!T` and fails | `expect(call()).to(fail_with("message"))`, or `fail_with<OutOfStock>()` for any error of that type |
| returns `?T`, absent | `expect(call()).to(be_nil())` |
| raises | `expect({ => call() }).to(raise_error())`, or `raise_error_with_message("...")` |
