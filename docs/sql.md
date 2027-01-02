# SQL databases (`able.sql`)

One API for SQLite files and PostgreSQL servers. Each example is a whole
program; what it prints follows it.

```able
import able.sql
import able.sql.{Database}

fn main() -> !void {
  db := Database.open("sqlite::memory:")!
  db.execute("create table notes (id integer primary key, text text not null, stars integer)")!

  first := db.execute("insert into notes (text, stars) values (?, ?)", ["buy milk", nil])!
  print(first.last_id)
  db.execute("insert into notes (text, stars) values (?, ?)", ["call Ann", 3])!

  for row in db.query("select id, text, stars from notes order by id")! {
    stars := row.optional<i64>("stars")!.value or { 0 }
    print(`${row.read<i64>("id")!} ${row.read<String>("text")!} ${stars}`)
  }
  print(db.query_one("select count(*) from notes where stars > ?", [2])!.read<i64>(0)!)
  db.close()!
}
```

```
1
1 buy milk 0
2 call Ann 3
1
```

| Call | Gives |
|---|---|
| `query(sql, args)` | the rows, one by one |
| `query_one(sql, args)` | the first row; an error of kind `NoRow` when there is none |
| `query_first(sql, args)` | the first row or nil, to `match` on |
| `execute(sql, args)` | what a change did: `rows_affected`, and on SQLite `last_id` |
| `execute_script(sql)` | nothing; runs statements separated by `;` |
| `prepare(sql)` | a checked statement with `query` and `execute` of its own |
| `transaction { tx => ... }` | what the block gives, after all of it was done |

## Arguments

Write a placeholder for each value, in the way of the database: `?` on
SQLite, `$1`, `$2` on PostgreSQL. The values travel apart from the text of the
statement, so whatever a visitor typed stays a value. Do not put values into
the text with `${...}`. Names of tables and columns cannot be arguments; choose
them from a list of your own.

An argument is a number, a `bool`, a `String`, bytes (`Array u8`), a `Decimal`,
a `DateTime` or `SystemTime`, a `Uuid`, a `?T` of these, or nil. A type of yours
becomes one by implementing `ToSql`, and can be read when it implements
`FromSql`.

## Rows and your own types

`row.read<T>(column)` takes the name of a column or its position from 0. NULL is
an error for it that names the column; `row.optional<T>(column)!.value` gives nil.
`string`, `integer`, `number` and `bool` are short for the common types.

A struct with `FromRow` can be read as a whole. A derived one reads each field
from the column of its name, or of another that the derive gives (`derive FromRow
for User { id: "user_id" }`); NULL needs a `?T`, and other columns do not matter:

```able
import able.collections.array
import able.sql.{Database, FromRow}

struct User { id: i64, name: String, email: ?String }
derive FromRow for User

fn main() -> !void {
  db := Database.open("sqlite::memory:")!
  db.execute_script("
    create table users (id integer primary key, name text not null, email text);
    insert into users (name, email) values ('Ada', 'ada@example.com'), ('Bob', null);
  ")!
  users := db.query("select * from users order by name")!.read_all<User>()!
  for user in users { print(`${user.name}: ${user.email or { "no address" }}`) }

  row := db.query_one("select * from users where name = ?", ["Bob"])!
  print(row)
  print(User.from_row(row)!.name)
  print(row.read<String>("email") match { case error: Error => error.message(), case text: String => text })
  print(row.read<i64>("name") match { case error: Error => error.message(), case _ => "" })
}
```

```
Ada: ada@example.com
Bob: no address
id=2 name=Bob email=null
Bob
column "email": expected a text, got NULL
column "name": expected an integer, got a text
```

Columns with other names can be renamed in the query (`select user_id as id`);
or write `from_row` by hand, with `row.read` for each field.

`query` reads rows as you ask for them, so a result can be larger than memory.
Until the last one is read the rows keep a connection. A `for` loop gives it
back however it ends, and so do `read_all`, `map` and the other methods of
iterators; rows that you take one by one with `next_row` need a `close` when you
stop early. A database in memory has one connection only and reads all rows at
once.

An error after the first rows is raised by the loop, and returned by `read_all`
and `next_row`.

## Transactions

What a `transaction` block does happens as a whole, or not at all when the
block returns or raises an error:

```able
import able.sql.{Database, Queries}

struct TooPoor { name: String }
impl Error for TooPoor {
  fn message(self: Self) -> String { `${self.name} has not enough` }
  fn cause(self: Self) -> ?Error { nil }
}

fn balance(on: Queries, name: String) -> !i64 {
  on.query_one("select balance from accounts where name = ?", [name])!.read<i64>(0)
}

fn transfer(db: Database, from: String, to: String, amount: i64) -> !void {
  db.transaction { tx =>
    change := tx.prepare("update accounts set balance = balance + ? where name = ?")!
    change.execute([amount, to])!
    change.execute([-amount, from])!
    if balance(tx, from)! < 0 { return TooPoor { name: from } }
    void
  }
}

fn main() -> !void {
  db := Database.open("sqlite::memory:")!
  db.execute_script("create table accounts (name text primary key, balance integer); insert into accounts values ('ann', 100), ('bob', 0)")!
  transfer(db, "ann", "bob", 70)!
  print(transfer(db, "ann", "bob", 70) match { case error: Error => error.message(), case _ => "done" })
  print(`${balance(db, "ann")!} ${balance(db, "bob")!}`)
}
```

```
ann has not enough
30 70
```

Use `tx` in the block; `db` would take another connection. A function that
takes `Queries` works with both. `tx.transaction` inside a transaction undoes
only its own part when it fails.

On SQLite one transaction runs at a time and the others wait. On PostgreSQL they
run together; where that can go wrong, begin the block with
`tx.execute("set transaction isolation level serializable")!` and run it again
when it fails with `SerializationFailure`. `retry` of `able.concurrency` does
that with `retry_on`.

## Errors

Every error is an `SqlError` with a `kind` to branch on, the message, and the
`code` of the database:

```able
import able.sql.{Database, SqlError, UniqueViolation}

fn main() -> !void {
  db := Database.open("sqlite::memory:")!
  db.execute("create table users (name text unique)")!
  for name in ["ada", "ada"] {
    db.execute("insert into users values (?)", [name]) match {
      case error: SqlError => if error.kind == UniqueViolation { print(`${name} is taken`) } else { return error },
      case _ => print(`welcome, ${name}`)
    }
  }
  print(db.query("selct 1") match { case error: SqlError => `${error.message} (${error.code})`, case _ => "" })
}
```

```
welcome, ada
ada is taken
near "selct": syntax error (1)
```

`UniqueViolation`, `ForeignKeyViolation` and `ConstraintViolation` say which
constraint does not hold; `SerializationFailure`, `TimedOut` and `ConnectionLost`
are those where trying again can help. The others are `InvalidSql`, `NoRow`,
`WrongType`, `Interrupted`, `Misuse` and `Other`.

## Connections

A `Database` can be shared by all tasks. It opens up to `max_connections`
connections as they are needed, and a task that finds them all in use waits up
to `wait_timeout`:
`Database.open(url, DatabaseOptions { ...DatabaseOptions.default(), max_connections: 4 })`.
`with_database(url) { db => ... }` closes it at the end.

A task that is cancelled, also by `with_timeout`, stops its query, and its
transaction is undone. The connection is used again if it can be.

## SQLite

`sqlite:notes.db` is a file relative to the working directory, `sqlite:/var/notes.db`
an absolute one; a `Path` works as well. The program uses the SQLite library
of the system. When it is missing `Database.open` says so;
`DatabaseOptions.sqlite_library` names another file.

- Foreign keys are checked, which SQLite by itself does not do.
- A new file gets a write-ahead log (`journal_mode = wal`), so that readers and
  the writer do not wait for each other. While it is open there are two more
  files beside it. The mode of a file that exists is left alone.
- SQLite has only integers, floats, texts and bytes. A `bool` is stored as 0 or
  1; a `Decimal`, a time (in ISO 8601, UTC) and a `Uuid` as text, and `read` turns
  them back. Declare a column for decimals as `text`: `decimal` and `numeric`
  columns make floats of them. A time that SQLite made (`current_timestamp`)
  can be read as a `DateTime` too.
- A statement runs on the thread of its task. Very long queries take a
  processor away from other tasks, as other computing does.

## PostgreSQL

The URL is `postgres://user:password@host:5432/name`; a special character in the
password is written as `%XX`. Without a user the name of the one who runs the
program counts, and without a database one that is called like the user.
`?application_name=till` shows in the server's list of sessions.

**Encryption** is chosen by `?sslmode=` in the URL, with the meanings that other
PostgreSQL clients give it:

| `sslmode` | |
|---|---|
| `disable` | never encrypted |
| `allow` | encrypted only if the server insists |
| `prefer` | encrypted if the server can; the default |
| `require` | always encrypted, but whoever answers may be somebody else |
| `verify-ca&sslrootcert=root.pem` | the root in the file must vouch for the server |
| `verify-full` | also, the server's certificate must be for this host |

Only the last keeps out everybody on the way. Use it for a server on another
machine: `postgres://ann:secret@db.example/shop?sslmode=verify-full`. It trusts the roots
that the Java runtime trusts, or only those in the file `sslrootcert`, if given.
`sslcert` and `sslkey` name the files (PEM) of a certificate for the client.

The password itself is not sent: logging in works with `scram-sha-256` and `md5`.
A server that wants it in clear text gets it only on the same machine or when its
certificate was checked.

- The server finds out the types of arguments from the statement. Where it
  cannot, say it: `select $1::bigint`.
- `execute` has no `last_id`. Ask for it:
  `db.query_one("insert into notes (text) values ($1) returning id", [text])!.read<i64>(0)!`.
- `bool`, integers, floats, `numeric`, `bytea`, `timestamp`, `timestamptz` and `uuid`
  arrive as their Able types, everything else as text: a `date` can be read as a
  `DateTime`, `jsonb` as a `String` for `json.parse`, an array as `{1,2}`. A
  `timestamp` without a zone is taken for UTC.
- After an error in a transaction the server refuses all further statements
  in it. Put a statement that may fail into a `tx.transaction { part => ... }` of
  its own.
- A query sends 500 rows at a time. In a transaction, a statement that runs while
  rows are unread first reads the rest of them into memory.
- `copy`, `listen` and Unix sockets are not supported.
