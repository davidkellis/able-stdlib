# Passwords, encryption, signatures, random values

Each example is a whole program.

| To | use |
|---|---|
| store the passwords of users | `able.crypto.password` |
| keep data secret, and notice changes | `able.crypto.cipher` |
| prove who wrote something, to everybody | `able.crypto.ed25519` |
| prove it to those who share a key | `able.crypto.hmac` |
| get several keys from one | `able.crypto.hkdf` |
| make keys and tokens | `able.crypto.random` |
| identify things | `able.uuid` |
| fingerprint data | `able.crypto.sha256`, `sha512`, `sha3_256`, `sha3_512` |

`md5` and `sha1` are broken; they are here for old formats. Failures are a
`CryptoError`, whose `kind` is `InvalidKey`, `NotAuthentic` or `Malformed`.

## Passwords

```able
import able.crypto.password

fn main() -> !void {
  stored := password.hash("correct horse")

  if password.verify("correct horse", stored)! { print("welcome") }
  if !password.verify("wrong horse", stored)! { print("no") }
}
```

`hash` gives text for the database, `$pbkdf2-sha256$i=600000,l=32$...`. It
contains its random salt, so equal passwords differ, and its parameters, so old
hashes keep working after the default is raised. Both functions take a few
tenths of a second on purpose: that is what a thief must spend on each guess.
Limit how many of them a server runs at once.

When a user has logged in and `password.is_outdated(stored)` is true, store a new
`hash`. `PasswordOptions { iterations: ... }` changes the amount of work.

## Encryption

```able
import able.crypto.cipher
import able.crypto.cipher.{Cipher}

fn main() -> !void {
  key := cipher.new_key()
  box := Cipher.aes_gcm(key)!

  sealed := box.encrypt("4111 1111 1111 1111", "customer 7")
  print(box.decrypt_text(sealed, "customer 7")!)
  print(box.decrypt_text(sealed, "customer 8") or { error => error.message() })
}
```

```
4111 1111 1111 1111
cannot decrypt: the data was changed, or encrypted with another key or context
```

- The second argument, which may be left out, is a context: not secret and not
  stored, but `decrypt` needs the same one. Here it keeps somebody who can write
  to the database from giving one customer the card of another.
- `encrypt` makes a new random nonce each time and puts it in front of the
  result, 28 bytes longer than the data with the tag. There is no way to pass
  one, since using a nonce twice breaks both ciphers. Take a new key before 2^32
  messages.
- `Cipher.chacha20_poly1305(key)` is the other cipher. Choose it when a format
  asks for it; AES-GCM is faster on current processors.
- A key belongs in a secret store, as bytes or `hex.encode(key)`, not in the
  program.

For data that a passphrase opens, make the key from it and keep the salt with
the data:

```able
import able.crypto.cipher.{Cipher}
import able.crypto.password
import able.crypto.random

fn main() -> !void {
  salt := random.bytes(16)
  box := Cipher.aes_gcm(password.derive_key("open sesame", salt, 32))!
  sealed := box.encrypt("the treasure is in the cave")

  again := Cipher.aes_gcm(password.derive_key("open sesame", salt, 32))!
  print(again.decrypt_text(sealed)!)
}
```

One random secret serves several purposes through `able.crypto.hkdf`:
`hkdf.derive_key(secret, "session cookies", 32)` and
`hkdf.derive_key(secret, "download links", 32)` are unrelated keys. Use it for
random secrets only; passphrases need the slow `password.derive_key`.

## Signatures

```able
import able.crypto.ed25519.{PublicKey, SigningKey}

fn main() -> !void {
  key := SigningKey.generate()
  release := "able 1.2.0"
  signature := key.sign(release)

  published := key.public_key().to_bytes()
  author := PublicKey.from_bytes(published)!
  print(author.verify(release, signature))
  print(author.verify("able 6.6.6", signature))
}
```

`key.to_bytes()` and `SigningKey.from_bytes` store the secret half.

When both sides hold the same secret, as with webhooks, a message
authentication code is enough and faster:

```able
import able.crypto.hmac
import able.crypto.random
import able.text.string

fn main() -> void {
  secret := random.bytes(32)
  body := `{"paid": true}`
  expected := hmac.sha256_hex(secret, body.bytes().to_array())
  received := hmac.sha256_hex(secret, body.bytes().to_array())
  print(hmac.equal(received, expected))
}
```

Compare secrets that come from outside (codes, tokens, API keys) with
`hmac.equal`, not `==`: how long `==` takes tells how much of a guess was right.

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
    password.push_string(letters.read_slot(random.int_in(0, letters.len())))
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
