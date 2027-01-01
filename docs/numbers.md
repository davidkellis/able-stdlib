# Numbers

Each example is a whole program; what it prints follows it.

| For | use |
|---|---|
| counting, indexes, most arithmetic | the primitive `i64`, `f64`, ... |
| money, prices, rates: digits that people wrote | `Decimal` of `able.numbers.decimal` |
| integers of any size | `BigInt` and `BigUint` of `able.numbers.bigint` and `biguint` |
| exact fractions such as 1/3 | `Rational` of `able.numbers.rational` |
| averages, spread, trends | [`able.math.stats`](#statistics-ablemathstats) |

## Limits (`able.numbers.bounds`)

```able
import able.numbers.bounds

fn main() -> void {
  print(i64.max_value())
  print(u8.max_value())
  lowest := i64.max_value()
  for price in [30_i64, 12, 25] { if price < lowest { lowest = price } }
  print(lowest)
}
```

```
9223372036854775807
255
12
```

`min_value()` is the other end. Generic code asks for `T: Bounded`. For a float
these are the largest finite values; `f64.infinity()` is in `able.numbers.float`.

## Bits

Every integer type counts its bits, and unsigned ones the zeros at either end:

```able
import able.std

fn main() -> void {
  flags := 0b1011_0000_u8
  print(`${flags.bit_count()} of ${flags.bit_length()} bits, ${flags.trailing_zeros()} zeros at the end, ${flags.leading_zeros()} in front`)
}
```

```
3 of 8 bits, 4 zeros at the end, 0 in front
```

## Sorting and looking up floats (`able.numbers.float`)

Floats sort like other numbers, with NaN after everything. NaN is not equal
to itself, so floats have no `Eq` or `Hash` and cannot be the keys of a
`HashMap`. `to_key()` gives a number that can:

```able
import able.collections.array
import able.collections.hash_map
import able.numbers.float.{FloatKey}

struct Person { name: String, height: f64 }

fn main() -> void {
  people := [Person { name: "Ann", height: 1.71 }, Person { name: "Bo", height: 1.84 }, Person { name: "Cy", height: 1.65 }]
  print(people.sorted_by { person => person.height }.map { person => person.name })
  print(people.sorted_by { person => -person.height }.map { person => person.name })
  tallest := people.max_by { person => person.height } or { return }
  print(tallest.name)
  by_height: HashMap FloatKey String := HashMap.new()
  for person in people { by_height[person.height.to_key()] = person.name }
  print(by_height.get(1.84.to_key()))
}
```

```
[Cy, Ann, Bo]
[Bo, Ann, Cy]
Bo
Bo
```

NaN is the same key as NaN, and -0.0 the same as 0.0. Between two floats `<`
and `==` are those of IEEE 754, false with NaN; `a.cmp(b)` is the order used
for sorting. `a.partial_cmp(b)` is nil when one of them is NaN.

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

  ## 1000 at 3.5 % a year, after five years.
  print((Decimal.parse("1.035")!.pow(5) * 1000).round(2))
}
```

```
0.30000000000000004
0.3
59.97 + 11.39 = 71.36
total      71.36 EUR
1187.69
```

`Decimal.new(19, 2)` is 19 with two digits after the point, 0.19. `+`, `-`
and `*` are exact however long the result gets, take an integer on either
side, and so do comparisons (`balance < 0`). `sum`, `max`, `abs`, `clamp` and
`pow` work as for every number; `pow` multiplies exactly, so the digits add up.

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

`BigInt` and `BigUint` have `+`, `-`, `*` and `%`; `div_mod` gives the quotient
and the remainder of a division, and `pow_mod` of a `BigInt`
the remainder of a large power.

## Fractions (`able.numbers.rational`)

```able
import able.collections.array
import able.numbers.rational.{Rational}

fn main() -> void {
  third := Rational.new(2, 6)
  print(third)
  print(third + third + third == Rational.from_i64(1))
  print(-third / Rational.new(1, 2))
  print([Rational.new(1, 2), third].sorted())
  print(third.to_f64())
}
```

```
1/3
true
-2/3
[1/3, 1/2]
0.3333333333333333
```

Numerator and denominator are `i64`; a result that needs more raises an
`OverflowError`, and dividing by zero a `DivisionByZeroError`.

## Statistics (`able.math.stats`)

```able
import able.collections.array
import able.math.stats
import able.text.format
import able.text.string

struct Run { size: f64, millis: f64 }

fn main() -> void {
  runs := [
    Run { size: 1.0, millis: 12.1 },
    Run { size: 2.0, millis: 19.8 },
    Run { size: 3.0, millis: 31.0 },
    Run { size: 4.0, millis: 41.5 },
    Run { size: 5.0, millis: 50.4 }
  ]
  times := runs.map { run => run.millis }
  print(`mean ${stats.mean(times)!!.format("%.2f")}, median ${stats.median(times)!!}, deviation ${stats.stddev(times)!!.format("%.2f")}`)
  print(`95% took at most ${stats.quantile(times, 0.95)!!.format("%.2f")}`)

  line := stats.linear_fit(runs.map { run => run.size }, times)!!
  print(`a size of 10 will take about ${line.at(10.0).format("%.1f")}`)

  for { from, to, count } in stats.histogram(times, 3) { print(`${from.format("%5.1f")} - ${to.format("%4.1f")}: ${"*".repeat(count)}`) }
}
```

```
mean 30.96, median 31.0, deviation 15.57
95% took at most 48.62
a size of 10 will take about 99.8
 12.1 - 24.9: **
 24.9 - 37.6: *
 37.6 - 50.4: **
```

Every function takes anything iterable of `f64`, and gives nil where there is
no answer, such as the mean of nothing.

- `variance`, `stddev` and `covariance` divide by n - 1, for a sample;
  `population_variance` and `population_stddev` divide by n.
- `quantile` interpolates between the two nearest values (type 7, as NumPy, R
  and spreadsheets do). `quantiles(times, [0.5, 0.95, 0.99])` sorts once for all.
- `correlation(xs, ys)` lies between -1 and 1.
- The most common value needs no function of its own:
  `Counter.from(values).most_common(1)` ([collections](collections.md)).

A `Summary` takes values one at a time and does not keep them. Two of them,
from two tasks perhaps, merge into one:

```able
import able.math.stats.{Summary}

fn main() -> void {
  morning := Summary.from([12.0, 15.0])
  evening := Summary.new()
  for degrees in [9.0, 8.0, 11.0] { evening.add(degrees) }

  morning.merge(evening)
  print(`${morning.count} values from ${morning.min} to ${morning.max}, mean ${morning.mean()!!}`)
}
```

```
5 values from 8.0 to 15.0, mean 11.0
```
