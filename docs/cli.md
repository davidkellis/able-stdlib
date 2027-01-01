# Command lines (`able.cli`)

Declare what the command line may contain, parse `os.args()`, and read typed
values through the handles the declarations returned.

```able
import able.cli.{CliCommand}
import able.numbers.parse
import able.os
import able.text.string

fn main() -> void {
  cmd := CliCommand.new("greet", "Greets people").version("1.2.0")
  count := cmd.option("-n, --count N", "Times to greet", i32.parse).default("1").env("GREET_COUNT")
  loud := cmd.flag("-l, --loud", "Shout")
  names := cmd.arg("NAME", "Who to greet").many().required()
  args := cmd.parse_or_exit(os.args())

  for name in args.get(names) {
    for _ in 1..args.get(count) {
      print(if args.get(loud) { `HELLO, ${name.to_upper()}!` } else { `Hello, ${name}.` })
    }
  }
}
```

```
$ greet -ln2 Ann Bob
HELLO, ANN!
HELLO, ANN!
HELLO, BOB!
HELLO, BOB!
$ greet --help
Greets people

Usage: greet [OPTIONS] NAME...

Arguments:
  NAME  Who to greet

Options:
  -n, --count N  Times to greet [default: 1] [env: GREET_COUNT]
  -l, --loud     Shout
  -h, --help     Show this help
  -V, --version  Show the version
$ greet -n x Ann            # exits with 2; this goes to standard error
greet: invalid value "x" for -n: invalid digit in i32 literal: "x"
Usage: greet [OPTIONS] NAME...
Try 'greet --help' for more information.
```

## Declarations

| Declaration | `args.get(handle)` |
| --- | --- |
| `cmd.flag("-l, --loud", help)` | `bool`; `args.count(handle)` counts `-vvv` |
| `cmd.option("-n, --count N", help, i32.parse)` | `?i32` |
| the same with `.required()` or `.default("1")` | `i32` |
| the same with `.many()` | `Array i32` |
| `cmd.arg("NAME", help)` | `String` |
| the same with `.default("x")` / `.optional()` / `.many()` | `String` / `?String` / `Array String` |

- The third argument turns the text into a value; without it the value is the
  text. Use a type's `parse` (`Url.parse`, `Date.parse`, or `i32.parse` and the other
  numbers with `import able.numbers.parse`), `one_of(["text", "json"])`, or a
  lambda returning `!T`: `{ text: String -> !Color => find_color(text) }`.
- Defaults are text and go through the same parser, so help can show them.
- `.env("NAME")` reads an environment variable when the command line gives no
  value. The order is command line, non-empty variable, default.
- `.many()` accepts none; add `.required()` to demand at least one. One
  positional argument may be `many()`, in any place (`cp SOURCE... TARGET`).

`--name value`, `--name=value`, `-n value`, `-nvalue` and clusters such as
`-xvf FILE` are accepted, in any order with positional arguments, until `--`.
A value that starts with `-` must be attached (`--name=-x`); negative numbers
need not be. The last of a repeated option counts.

## Subcommands

`command` returns another `CliCommand`, which can have subcommands of its own.
Options of a parent are accepted before and after the subcommand's name.

```able
import able.cli.{CliCommand, one_of}
import able.numbers.parse
import able.os

fn main() -> !void {
  app := CliCommand.new("notes", "Keeps notes").version("0.3")
  file := app.option("-f, --file FILE", "The notes file").default("notes.txt").env("NOTES_FILE")

  add := app.command("add", "Adds a note")
  text := add.arg("TEXT", "What to note")
  tags := add.option("-t, --tag TAG", "Label the note").many()

  list := app.command("list", "Prints the notes")
  format := list.option("--format F", "text or json", one_of(["text", "json"])).default("text")
  limit := list.option("--limit N", "Print at most N notes", i32.parse)

  args := app.parse_or_exit(os.args())
  if args.is_command(add) {
    if args.get(tags).len() > 3 { return add.usage_error("a note can have at most 3 tags") }
    print(`${args.get(file)}: ${args.get(text)} ${args.get(tags).join(",")}`)
  } elsif args.is_command(list) {
    print(`${args.get(file)}: ${args.get(limit) or { 100 }} notes as ${args.get(format)}`)
  }
  void
}
```

`notes add -t a "buy milk" -tb` prints `notes.txt: buy milk a,b`; four tags end
the program with that message and exit code 2.

## Errors

`parse_or_exit` prints and exits. `cmd.parse(args)` returns `!CliArgs` and
prints nothing: its `CliError` has a `kind` (`UnknownOption`, `InvalidValue`,
`MissingArgument`, ...; also `HelpRequested` and `VersionRequested`, whose
message is the text to print), the offending `argument`, and the `usage` line.
`error.exit()` reports it as `parse_or_exit` does. Returned from `main`, it
prints its message and exits with 2, or 0 for help and version (that text then
goes to standard error).
