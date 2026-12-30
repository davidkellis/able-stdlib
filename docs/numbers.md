# Numbers

Each example is a whole program; what it prints follows it.

| For | use |
|---|---|
| counting, indexes, most arithmetic | the primitive `i64`, `f64`, ... |
| money, prices, rates: digits that people wrote | `Decimal` of `able.numbers.decimal` |
| integers of any size | `BigInt` and `BigUint` of `able.numbers.bigint` and `biguint` |
| exact fractions such as 1/3 | `Rational` of `able.numbers.rational` |
| averages, spread, trends | [`able.math.stats`](#statistics-ablemathstats) |

## Decimal numbers (`able.numbers.decimal`)

An `f64` cannot hold 0.1, so sums of prices drift. A `Decimal` holds the
digits as they are written:

```able
import able.numbers.decimal.{Decimal, HalfUp}

fn main() -> !void {
  print(0.1 + 0.2)
  print(Decimal.parse("0.1")! + Decimal.parse("0.2")!)

  price := Decimal.parse("19.99")!
  quantity := 3
  net := price * quantity
  tax := (net * Decimal.new(19, 2)).round(2, HalfUp)
  print(`${net} + ${tax} = ${net + tax}`)
  print((net + tax).format("total %,10.2f EUR"))
}
```

```
0.30000000000000004
0.3
59.97 + 11.39 = 71.36
total      71.36 EUR
```

`Decimal.new(19, 2)` is 19 with two digits after the point, 0.19. `+`, `-`
and `*` are exact however long the result gets, take an integer on either
side, and so do comparisons (`balance < 0`). `sum`, `max`, `abs` and `clamp`
work as for every number.

There is no `/`, because most quotients never end. `div` and `round` say how
many digits to keep, and round half to even unless told otherwise:

```able
import able.numbers.decimal.{Decimal, Ceiling, Down, HalfUp}

fn main() -> !void {
  eighth := Decimal.parse("0.125")!
  print(`${eighth.round(2)} ${eighth.round(2, HalfUp)} ${eighth.round(2, Ceiling)} ${eighth.round(5)}`)

  ## A bill of 100 for three people: the first one pays the odd cent.
  bill := Decimal.from_i64(100)
  share := bill.div(3, 2, Down)
  print(`${bill - share * 2} ${share} ${share}`)

  print(Decimal.parse("1.0")! == Decimal.parse("1.00")!)
  print(Decimal.parse("1,50") match { case error: Error => error.message(), case _ => "ok" })
}
```

```
0.12 0.13 0.13 0.12500
33.34 33.33 33.33
true
invalid Decimal literal: "1,50"
```

- The modes are `HalfEven`, `HalfUp`, `HalfDown`, `Up` (away from zero),
  `Down` (toward zero), `Ceiling` and `Floor`.
- A number remembers how many digits it was written with, and prints them:
  `2.50` stays `2.50`. That does not matter for `==` and `hash`.
  `trim_zeros` drops the zeros.
- `Decimal.from_f64(0.1)` is 0.1, the shortest decimal that means the same f64.
- In JSON a Decimal is written as a number with all its digits. Reading takes
  a number or a string. `json.parse` holds a number with a fraction as an f64,
  so only the first 15 significant digits of it are sure; exchange longer ones
  as strings. TOML writes a string and reads either.
- Coefficients up to an `i64` are computed without a BigInt.

`BigInt` has `div_mod` for the quotient and remainder of its division.
