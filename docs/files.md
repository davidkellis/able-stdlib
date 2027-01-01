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
| read and write in pieces | `fs.with_file(path) { file => ... }!`, which closes the file after; `fs.write_only()` or `fs.append_only()` behind the path open it for writing |
| when it was changed, how large it is | `fs.stat(path)!.modified`, `.size` |

```able
import able.std
import able.fs
import able.io.{BufferedReader}
import able.io.temp
import able.time.{Duration, SystemTime}

fn main() -> !void {
  temp.with_dir { dir =>
    log := dir / "tea.log"
    fs.with_file(log, fs.append_only()) { file =>
      for cup in 1..3 { file.write_line(`cup ${cup}`)! }
      void
    }!
    fs.with_file(log) { file =>
      for line in BufferedReader.wrap(file).lines() { print(line) }
      void
    }!
    print(SystemTime.now() - fs.stat(log)!.modified < Duration.from_mins(1))
  }
}
```

```
cup 1
cup 2
cup 3
true
```

A file reads and writes unbuffered; put `BufferedReader.wrap(file)` or
`BufferedWriter.wrap(file)` around it for many small pieces, and flush the writer
at the end. `io.with_open(resource) { r => ... }` does for a connection, a
database or anything else that is an `io.Close` what `with_file` does for a file.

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

`io.eprintln(text)` writes to the standard error, where messages belong that are
not the result of the program.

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

## Changes while the program runs

```able
import able.concurrency
import able.fs
import able.fs.watch
import able.io.temp

fn main() -> !void {
  temp.with_dir { dir =>
    watch.with_changes(dir) { changes =>
      fs.write_text(dir / "notes.txt", "tea")!
      for { path, kind } in changes {
        print(`${path.basename()} ${kind}`)
        break
      }
      void
    }
  }
}
```

prints `notes.txt created`. `changes` is a `Channel`, so `await` can wait for it
together with other things. The kinds are `Created`, `Modified`, `Removed` and
`Missed`, which means that more happened than the system could report: look at
everything again. New directories are watched too. A single file can be watched
as well. A save may arrive as several changes, so when you rebuild something,
read what else is there with `changes.try_receive()` first. On macOS changes
arrive with a delay of some seconds, as the JVM looks for them itself there.

## The user's directories

`os.config_dir("tea")` is where a program called tea keeps settings
(`~/.config/tea` on Linux), `os.data_dir("tea")` where it keeps data, and
`os.cache_dir("tea")` what it can make again. They follow the environment and
the custom of the system, only name a place, and are nil without a home
directory.

```able
import able.fs
import able.io.path.{Path}
import able.os
import able.text.string

fn main() -> void {
  place := os.config_dir("tea") or { fail_without_home() }
  settings := fs.read_text(place / "settings.toml") or { "" }
  print(settings.len_bytes())
}

fn fail_without_home() -> Path { raise Failure { message: "there is no home directory" } }
```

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
