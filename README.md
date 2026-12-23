# Able Standard Library

The standard library for the [Able programming language](https://github.com/davidkellis/able).

## Installation

Add to your project's `package.yml`:

```yaml
dependencies:
  able: "0.1.0"
```

Then run:

```
able deps install
```

Or, if you don't have a manifest, run `able setup` to install the stdlib globally.

## Modules

- **core** — errors, interfaces (Display, Clone, Eq, Hash, Iterator, etc.), options (Option, Result), iteration, numeric
- **collections** — Array, HashMap, HashSet, LinkedList, Vector, Deque, Queue, Heap, TreeMap, TreeSet, BitSet, LazySeq; [docs/collections.md](docs/collections.md) lists every operation's cost
- **text** — strings (search, trim, case, split, pad; chars vs graphemes explicit), Unicode char classification, number formatting (`text.format`), RE2-style regex (linear-time NFA; ASCII `\d \w \s \b` escapes; no backreferences), ASCII helpers
- **numbers** — integer/float parsing (`numbers.parse`), float classification (`numbers.float`), numeric bounds (`numbers.bounds`), BigInt, BigUInt, Rational, extended integer types
- **concurrency** — Future, Channel, Mutex wrappers
- **io** — streams, filesystem, path helpers; `io.glob` matches and finds paths by pattern, [docs/glob.md](docs/glob.md)
- **math** — float functions (trigonometric, exponential, logarithmic, pow, rounding) on the host math library, constants (`PI`, `E`, `INFINITY`, `NAN`, `EPSILON`), `gcd`/`lcm`/`isqrt`
- **time** — `Duration`, monotonic `Instant`, wall-clock `SystemTime`, UTC `DateTime` with ISO 8601 formatting/parsing, `sleep`
- **json** — parse and write JSON (`parse`, `stringify`, `stringify_pretty`); integers stay exact
- **crypto** — `md5`, `sha1`, `sha256`, `sha512` digests and `hmac`; `random` secure bytes and unbiased integers; [docs/crypto.md](docs/crypto.md)
- **hash** — `crc32`
- **encoding** — `base64` (standard and URL-safe), `hex`, `url` percent-encoding, `csv` (RFC 4180, streaming), `toml` (TOML 1.0); [docs/encoding.md](docs/encoding.md)
- **compress** — `gzip`, `zlib` and `deflate` over byte arrays and streams, `zip` archives; [docs/compress.md](docs/compress.md)
- **random** — `Random`: seedable xoshiro256** generator (`seeded`, entropy-seeded `default`/`from_entropy`), full-width integers, `next_f64` in [0, 1), unbiased `int_in`/`below`, `float_in`, `shuffle`, `choose`
- **uuid** — `Uuid`: `parse`, `to_string`, random `v4`, time-ordered `v7`
- **net** — `IpAddr`/`SocketAddr`, DNS lookup, `TcpListener`/`TcpStream`, `UdpSocket`; `net.url` (`Url` parse/format, query params); `net.http` (HTTP/1.1 `Server` with `Router`, `Client` over the host HTTP stack with HTTPS)
- **cli** — command-line options, arguments and subcommands with typed values and generated help; [docs/cli.md](docs/cli.md)
- **log** — leveled, structured logging as text or JSON lines, with child loggers and lazy messages; [docs/log.md](docs/log.md)

## Usage

Import modules with the `able.` prefix:

```able
import able.collections.hash_map.{HashMap}
import able.core.options.{Option, Some, None}
```

## License

EPL-2.0
