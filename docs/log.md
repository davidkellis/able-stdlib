# Logging (`able.log`)

Records have a level, a message and fields. The functions of `able.log` use a
default logger that writes text to standard error, from level info up.

```able
import able.log

fn dump() -> String { "a=1 b=2" }

fn main() -> void {
  log.info("listening") { f => f.set("port", 8080); f.set("host", "a b") }
  log.debug { => `state: ${dump()}` }
  requests := log.child { f => f.set("component", "http") }
  requests.warn("slow request") { f => f.set("path", "/x"); f.set("ms", 12.5) }
  log.error("boom") { f => f.error(DivisionByZeroError {}) }
}
```

```
2026-12-23T08:24:52.442Z INFO  listening port=8080 host="a b"
2026-12-23T08:24:52.460Z WARN  slow request component=http path=/x ms=12.5
2026-12-23T08:24:52.476Z ERROR boom error="division by zero"
```

- **Lazy.** The function that adds fields, and a message given as a function
  (`log.debug { => ... }`), run only when the level is enabled. An
  interpolated String is built before the call, so pass a function when the
  text is expensive.
- **Fields** are strings, bools, numbers, arrays, maps and every other type
  that implements `ToJson` ([JSON](json.md)); log other values as text (`` f.set("took", `${d}`) ``).
  `f.error(problem)` adds an error's message and that of its cause.
- **Children.** `log.child { f => ... }` and `logger.child { f => ... }` return
  a `Logger` that adds fixed fields to every record. Children share the level
  and output of their parent, also when these change later.
- **Tasks.** Any task may use any logger; every record is written whole.

## Configuration

`log.set_level(LogDebug {})` changes the level; `log.configure(LogOptions
{ ... })` changes everything: `level`, `format` (`LogText` or `LogJson`),
`output` (any `Writer`) and `timestamps` (leave them out when the system log
adds its own). `Logger.new(options)` makes a logger independent of the default
one. `LogLevel.parse` reads a level's name, so it fits a command-line option:

```able
import able.cli.{CliCommand, one_of}
import able.log
import able.log.{LogJson, LogLevel, LogOptions, LogText}
import able.os

fn work(job: i32) -> !i32 {
  if job == 2 { return DivisionByZeroError {} }
  job * 10
}

fn main() -> void {
  cmd := CliCommand.new("worker", "Runs three jobs")
  level := cmd.option("--log-level LEVEL", "debug, info, warn, error or off", LogLevel.parse).default("info").env("LOG_LEVEL")
  format := cmd.option("--log-format FORMAT", "text or json", one_of(["text", "json"])).default("text")
  args := cmd.parse_or_exit(os.args())
  log.configure(LogOptions {
    ...LogOptions.default(),
    level: args.get(level),
    format: if args.get(format) == "json" { LogJson {} } else { LogText {} }
  })

  log.info("starting") { f => f.set("jobs", 3) }
  for job in 1..3 {
    job_log := log.child { f => f.set("job", job) }
    job_log.debug { => `about to run job ${job}` }
    work(job) match {
      case problem: Error => job_log.error("job failed") { f => f.error(problem) },
      case result: i32 => job_log.info("job done") { f => f.set("result", result); f.set("note", "all good") }
    }
  }
}
```

`LOG_LEVEL=debug worker --log-format=json` prints records such as

```
{"time":"2026-12-23T08:27:03.821Z","level":"error","message":"job failed","job":2,"error":"division by zero"}
```

Times are UTC. A field called `time`, `level` or `message` takes the place of
the record's own. JSON has no NaN or infinity; they are logged as text. A failed write is ignored.
