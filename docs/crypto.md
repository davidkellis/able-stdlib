# Secure random values and UUIDs

Each example is a whole program. The digests (`able.crypto.sha256` and
others) and `able.crypto.hmac` are described in their source files.

## `able.crypto.random`

Keys, tokens and passwords need values nobody can predict. Use this package
for them, and `able.random` for simulations and repeatable sequences.

```able
import able.crypto.random
import able.encoding.hex
import able.text.string.{StringBuilder}

fn main() -> !void {
  token := hex.encode(random.bytes(16))
  print(`${token.len_bytes()} digits`)

  letters := "abcdefghijkmnpqrstuvwxyz23456789".split("")
  password := StringBuilder.new()
  for _ in 0...12 {
    password.push_string(letters.read_slot(random.int_in(0, letters.len() as i64) as i32))
  }
  print(`${password.finish()!.len_chars()} characters`)
}
```

`int_in(lo, hi)` draws from `lo` up to but not including `hi`, as
`Random.int_in` does, and `below(bound)` a `u64` under `bound`; both are free
of modulo bias.

## `able.uuid`

```able
import able.uuid.{Uuid}

fn main() -> !void {
  id := Uuid.parse("919108F7-52D1-4320-9BAC-F847DB4148A8")!
  print(`${id} is version ${id.version()}`)

  first := Uuid.v7()
  second := Uuid.v7()
  print(`${first < second} ${Uuid.v4() == Uuid.v4()}`)

  print(Uuid.parse("42") match { case error: Error => error.message(), case _: Uuid => "" })
}
```

`v4` is random. `v7` starts with the time in milliseconds, and each value is
greater than all earlier ones of the same process, so it keeps database
indexes compact; it also reveals when it was made. A `Uuid` can be compared,
ordered, used as a map key, and converted with `to_bytes` and
`Uuid.from_bytes`.
