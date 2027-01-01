# Running other programs (`able.process`)

A `Command` is a program with its arguments. Nothing runs before you ask for
a result, and how you ask says what you want back:

| | gives | when the program reports failure |
|---|---|---|
| `text()` | what it printed, without the last line end | `CommandFailed` |
| `lines()` | the lines it printed | `CommandFailed` |
| `run()` | an `Output`: status, `stdout`, `stderr` | a result like any other; see `success()` |
| `run_attached()` | nothing; it uses this program's terminal | `CommandFailed` |

All four are an `IOError` when the program cannot be started.

```able
import able.process.{Command}
import able.time.{Duration}

fn main() -> !void {
  sorted := Command.new("sort", ["-r"]).with_input("pear\napple\nfig\n")
  print(sorted)
  print(sorted.lines()!)

  print(Command.new("sh", ["-c", "echo $NAME in $(pwd)"]).with_env("NAME", "Ann").in_dir("/usr").text()!)

  Command.new("sh", ["-c", "echo no luck >&2; exit 3"]).text() match {
    case error: Error => print(error.message()),
    case text: String => print(text)
  }

  slow := Command.new("sleep", ["60"]).with_timeout(Duration.from_millis(50))
  print(slow.text() or { error => error.message() })

  checked := Command.new("test", ["-d", "/usr"]).run()!
  print(checked.success())
}
```

```
sort -r
[pear, fig, apple]
Ann in /usr
sh -c 'echo no luck >&2; exit 3' exited with 3: no luck
timed out after 50ms
true
```

- Arguments reach the program as they are. No shell reads them, so a `*`, a
  `$` or a space in a file name needs no quoting. Use `sh -c` when you want a
  shell, and never build its script from text that others wrote.
- `with_env` adds to this program's variables.
- Without `with_input` the program reads an empty input, so it never waits
  for the keyboard. `run_attached` does read it: use that for an editor or a
  progress display.

### No program is left behind

The program belongs to the call that runs it. It is ended when

- it takes longer than `with_timeout` allows,
- the task that waits for it is cancelled, also by a `with_tasks` or a
  `with_timeout` around it,
- this program ends, with `os.exit` or Ctrl-C as well.

It is asked first (SIGTERM), together with all that it has started, and what
still runs after 2 seconds is killed (SIGKILL). Only then does the call return
and do `ensure` blocks run. `with_grace` changes the 2 seconds; zero kills
without asking.

```able
import able.std
import able.fs
import able.io.temp
import able.process.{Command}
import able.time.{Duration}

fn main() -> !void {
  temp.with_dir { dir =>
    script := "trap 'echo saved > note; exit' TERM; while :; do sleep 0.1; done"
    server := Command.new("sh", ["-c", script]).in_dir(dir)
    print(server.with_timeout(Duration.from_millis(300)).text() or { error => error.message() })
    print(fs.read_text(dir / "note")!.trim())
  }!
}
```

```
timed out after 300ms
saved
```

A program that has detached itself, as a daemon does, is not touched.

For output while the program still runs, start it with `process.spawn` and a
`ProcessSpec`; `stdout(handle)` is then an `IoHandle` to read from, and `wait`
gives the status. Such a program is yours to end: `process.stop(handle)` does
it in the same way.

## Being asked to end (`able.os.signals`)

Ctrl-C and `kill` end a program at once. To finish something first, wait for
the signal:

```able
import able.os.signals
import able.process.{Command}

fn main() -> !void {
  heard := signals.listen()
  Command.new("sh", ["-c", "kill -TERM $PPID"]).run()!

  print(`${heard.receive()!!}: saving`)
  heard.close()
}
```

prints `terminate: saving`. `listen` gives a `Channel` of `Interrupt` (Ctrl-C)
and `Terminate` (`kill`, a service manager, a container that stops), so `await`
can wait for it together with other work. While it is open, signals no longer
end the program; close it before a long clean-up, so that a second Ctrl-C does.
A program that has nothing else to wait for calls `signals.wait()`.
