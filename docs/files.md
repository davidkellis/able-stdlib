# Files, paths and directories

`able.io.path` names files, `able.fs` works on them, `able.io.temp` makes
temporary ones, `able.io.glob` finds them by pattern ([glob.md](glob.md)) and
`able.os` knows the current and home directories.

Every function that takes a path takes a `Path` or a `String`. Every function
that returns a path returns a `Path`. Every operation that can fail returns
`!T` with an `IOError`, whose `kind` tells what happened and whose `path` says
where.

```able
import able.fs
import able.io.temp

fn main() -> !void {
  temp.with_dir { dir =>
    notes := dir / "notes"
    fs.create_dir(notes)!
    fs.write_text(notes / "today.md", "# Today\n")!
    fs.append_text(notes / "today.md", "buy milk\n")!
    fs.write_text(notes / "2024" / "old.txt", "long ago\n", fs.WriteOptions { create_dirs: true })!

    for line in fs.read_lines(notes / "today.md")! { print(line) }

    for entry in fs.walk(notes)! {
      if entry.is_file { print(`${entry.path.relative_to(dir)}: ${fs.stat(entry.path)!.size} bytes`) }
    }
  }
}
```

## Paths

A `Path` is a value taken apart from text. It never looks at the disk.

```able
import able.io.path.{Path}

fn main() -> void {
  source := Path.new("/home/ann/app/src/main.able")
  print(source.basename())                     ## main.able
  print(source.stem())                         ## main
  print(source.extension() or { "none" })      ## able
  print(source.parent())                       ## /home/ann/app/src
  print(source.parent() / "../README.md")      ## /home/ann/app/README.md
  print(source.with_extension("jar"))          ## /home/ann/app/src/main.jar
  print(source.relative_to("/home/ann"))       ## app/src/main.able
  print(Path.new("a//b/./c/..") == Path.new("a/b"))  ## true
}
```

`os.absolute(path)` puts a relative path below the current directory and
`os.expand_home("~/notes")` replaces the `~`; both need the process, so they
are in `able.os` with `os.cwd()`, `os.chdir(path)` and `os.home_dir()`.

## Whole files and lines

| To | Use |
|---|---|
| read everything | `fs.read_text`, `fs.read_bytes`, `fs.read_lines` |
| read large files line by line | `for line in fs.lines(path)` |
| replace the contents | `fs.write_text`, `fs.write_bytes`, `fs.write_lines` |
| add to the end | `fs.append_text`, `fs.append_bytes` |
| read and write in pieces | `File.open(path)`, `File.create(path)`, with `io.BufferedReader` and `io.BufferedWriter` |

An error says which file it was about: `notes.txt: no such file or directory`.
Its `kind` is there to act on: `case IOError { kind: NotFound } => ...`.

## The terminal and standard input

| To | Use |
|---|---|
| ask for one line | `io.ask("Your name? ") -> ?String` |
| read line by line, as lines arrive | `for line in io.stdin_lines()` |
| read everything | `io.stdin_text()!` |

```able
import able.io

fn main() -> void {
  name := io.ask("Your name? ") or { "stranger" }
  print(`Hello, ${name}.`)
}
```

`ask` gives nil when the input has ended. `stdin_lines` reads ahead, so do not
mix it with `ask`.

## The tree

`fs.create_dir` makes one directory and fails if it exists; `fs.create_dir_all`
makes the whole path and does not mind. `fs.remove` removes a file, a link or an
empty directory; `fs.remove_all` removes everything below too, and a missing
path is no error. `fs.copy_file` and `fs.copy_dir` refuse to replace anything
unless told `fs.CopyOptions { overwrite: true }`. `fs.rename` moves.

`fs.read_dir` lists one directory; `fs.walk` goes down the tree and skips
directories on request.

## Errors

```able
import able.fs
import able.io.{IOError, NotFound}

fn main() -> void {
  fs.read_text("no-such-file.txt") match {
    case text: String => print(text),
    case IOError { kind: NotFound, path } => print(`there is no ${path or { "file" }}`),
    case error: Error => print(`cannot read: ${error.message()}`)
  }
}
```
