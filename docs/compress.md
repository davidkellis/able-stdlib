# Compression (`able.compress`)

Each example is a whole program.

## gzip, zlib and deflate

`able.compress.gzip`, `able.compress.zlib` and `able.compress.deflate` have
the same functions; they differ in the wrapper around the data. Use `gzip`
for files, `zlib` or `deflate` when a format asks for them.

```able
import able.compress.gzip
import able.io.{decode_utf8, string_to_bytes}

fn main() -> !void {
  packed := gzip.compress(string_to_bytes("a line of text\n".repeat(1000)))
  print(`${packed.len()} bytes`)
  print(`${decode_utf8(gzip.decompress(packed)!)!.len_bytes()} bytes again`)

  gzip.decompress(string_to_bytes("not gzip")) match {
    case error: Error => print(error.message()),
    case _ => print("impossible")
  }
}
```

For streams, `with_writer` compresses into any `io.Writer` and `with_reader`
reads the contents of compressed data from any `io.Reader`:

```able
import able.compress.{CompressOptions}
import able.compress.gzip
import able.fs.{File}
import able.io.{BufferedReader}
import able.io.temp

fn main() -> !void {
  dir := temp.dir("logs-")!
  path := `${dir.path}/log.gz`

  file := File.create(path)!
  gzip.with_writer(file, CompressOptions { level: 9 }) { out =>
    for n in 1..3 { out.write_string(`event ${n}\n`)! }
    void
  }!
  file.close()!

  packed := File.open(path)!
  gzip.with_reader(packed) { input =>
    for line in BufferedReader.wrap(input).lines() { print(line) }
    void
  }!
  packed.close()!
  temp.cleanup(dir)!
  void
}
```

`with_writer` completes the data when its body succeeds. When the body fails,
the data stays incomplete and readers report it as truncated. `gzip.writer`
and `gzip.reader` give the stream itself, to be closed by hand; closing it
does not close the stream underneath.

A few kilobytes can decompress to gigabytes. Read untrusted data through
`gzip.reader` and stop at a limit instead of calling `decompress`.

## Zip archives

```able
import able.compress.zip
import able.io.{decode_utf8, string_to_bytes}
import able.io.temp

fn main() -> !void {
  dir := temp.dir("zip-")!
  path := `${dir.path}/site.zip`

  zip.with_new_archive(path, nil) { archive =>
    archive.add("index.html", string_to_bytes("<h1>Hello</h1>"))!
    archive.add("css/site.css", string_to_bytes("h1 { color: teal }"))
  }!

  zip.with_archive(path) { archive =>
    for entry in archive.entries { print(`${entry.name}: ${entry.size} bytes`) }
    print(decode_utf8(archive.read("index.html")!)!)
    archive.extract_all(`${dir.path}/site`)
  }!
  temp.cleanup(dir)!
  void
}
```

`archive.reader(name)` streams a large entry, `writer.add_from(name, reader)`
adds one, and `ZipWriter.new(sink)` writes an archive to any `io.Writer`.
Reading needs a file, because the list of entries stands at the end.

`extract_all` writes nothing if any entry's name would lead out of the target
directory (`../x`, `/x`, `C:\x`); `zip.is_safe_name` is the test it uses, and
`ZipWriter` refuses such names too. Entries are checked against their
checksums as they are read.

## Errors

Every operation returns a `CompressError` whose `kind` says what happened
(`CorruptData`, `TruncatedData`, `UnsupportedFeature`, `UnsafeName`,
`MissingEntry`, `DuplicateEntry`), or the `IOError` of the file or stream it
works on.
