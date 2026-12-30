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
- `with_timeout` kills the program itself. Programs that it had started live on.

For output while the program still runs, start it with `process.spawn` and a
`ProcessSpec`; `stdout(handle)` is then an `IoHandle` to read from, and `wait`
gives the status.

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
