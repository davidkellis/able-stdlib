# Concurrency utilities (`able.concurrency`)

`spawn`, `Future`, `Channel`, `Mutex` and `await` are described in spec §12.
`with_lock(mutex) { => ... }` of `able.concurrency` runs a block under a lock.
This page covers the utilities built on them. Everything is imported from
`able.concurrency`; `Duration` and `Instant` come from `able.time`.

## Tasks that end together

`with_tasks` runs a block that can start tasks, and ends only when all of
them have. None is left running behind your back, and no error is lost: the
first one cancels the other tasks and is what `with_tasks` returns.

```able
package main

import able.concurrency.{with_tasks}

fn price(shop: String) -> !i64 {
  shop match {
    case "north" => 12,
    case "south" => 9,
    case _ => Failure { message: `no shop called ${shop}` }
  }
}

fn cheapest(one: String, other: String) -> !i64 {
  with_tasks { tasks =>
    first := tasks.run { => price(one) }
    second := tasks.run { => price(other) }
    a := first.value()!
    b := second.value()!
    if a < b { a } else { b }
  }
}

fn main() -> void {
  print(cheapest("north", "south") or { 0 })
  print(cheapest("north", "east") match { case error: Error => error.message(), case _ => "found" })
}
```

```
9
no shop called east
```

Cancelling is cooperative (spec §12.2): it ends any waiting for a channel, a
lock, a timer or another task, and `with_tasks` lets the tasks finish their
`ensure` blocks. A task that only computes should look at
`future_cancelled()` now and then, or the group waits for it.

Waiting in an `ensure` block of a cancelled task would raise the cancellation
again. `despite_cancellation { => server.write(goodbye) }` runs such a last step
to its end.

`tasks.cancel()` cancels the tasks but not the block, for when the first
answer is enough. A task that may fail without ending the group handles its
error itself: `tasks.run { => load(url) or { fallback } }`.

## Failed tasks that nobody asks

A task keeps its error for whoever calls `value()`. If nobody does, and nobody
can any more, the error is printed on stderr with the place where it was
raised and that of the `spawn`, and the program goes on (spec §12.2.5). An
`Error` that the task's function returns counts as well. In `able test` such an
error makes the test fail that started the task. A service may want these errors
in its log instead:

```able
package main

import able.concurrency.{on_task_failure}
import able.core.errors.{Failure}

fn refresh(cache: String) -> void { raise Failure { message: `${cache} is not reachable` } }

fn main() -> void {
  on_task_failure { failure => print(`background: ${failure.error.message()}`) }
  spawn { refresh("prices") }
  future_flush()
}
```

```
background: prices is not reachable
```

`failure.report` has the whole text that would be printed. The handler gets one
failure after the other, and the program waits for it before it ends.

## Waiting for the first of several things

`await` takes a task, a channel, a timer, or a list of any of them, and gives
what `value()` of the task or `receive()` of the channel would give: a task
that failed gives its error, a channel that is closed and drained gives `nil`.
Of a list it takes one value; the others stay in their channels.

```able
package main

import able.concurrency.{Await, Channel}
import able.time.{Duration}

fn next(orders: Channel String, calls: Channel i64) -> String {
  await([orders, calls, Await.sleep(Duration.from_millis(20)) { => "nothing came" }]) match {
    case text: String => text,
    case table: i64 => `table ${table} calls`,
    case nil => "closed"
  }
}

fn main() -> !void {
  orders: Channel String := Channel.new(1)
  calls: Channel i64 := Channel.new(1)
  orders.send("green tea")
  print(next(orders, calls))
  calls.send(4)
  print(next(orders, calls))
  print(next(orders, calls))
  print(await(spawn { 6 * 7 })!)
}
```

```
green tea
table 4 calls
nothing came
42
```

## The same work for many items

`parallel_map(items, limit, f)` applies `f` in at most `limit` tasks at a
time and keeps the order. `try_parallel_map` is for an `f` that can fail, and
gives all results or the first error. The items are an array, a range or anything
else that can be iterated.

```able
package main

import able.concurrency.{parallel_map, try_parallel_map}
import able.numbers.parse

fn main() -> !void {
  print(parallel_map(1..4, 2) { n => n * n })
  print(try_parallel_map(["12", "34"], 8) { text => i64.parse(text) }!)
  print(try_parallel_map(["12", "x"], 8) { text => i64.parse(text) } match { case error: Error => error.message(), case _ => "fine" })
}
```

```
[1, 4, 9, 16]
[12, 34]
invalid digit in i64 literal: "x"
```

## Services that are slow, busy or down

```able
package main

import able.concurrency.{RateLimiter, RetryOptions, retry, with_timeout}
import able.time.{Duration}

struct Busy {}
impl Error for Busy {
  fn message(self: Self) -> String { "busy" }
  fn cause(self: Self) -> ?Error { nil }
}

fn main() -> !void {
  ## Three attempts, 100 ms and then 200 ms apart, up to half of it random.
  calls := 0
  print(retry { => calls += 1; if calls < 3 { Busy {} } else { `answer ${calls}` } }!)

  ## The options say how often, how long, and which errors are worth it.
  patient := RetryOptions {
    ...RetryOptions.default(),
    attempts: 10,
    first: Duration.from_millis(1),
    retry_on: { error => error.message() == "busy" }
  }
  print(retry(patient) { => calls += 1; if calls < 9 { Busy {} } else { `answer ${calls}` } }!)

  ## Work that takes too long is cancelled.
  print(with_timeout(Duration.from_secs(5)) { => "in time" }!)

  ## At most 100 a second, evenly spaced, however many tasks ask.
  limiter := RateLimiter.new(100, Duration.from_secs(1))
  for page in 1..3 {
    limiter.acquire()
    print(`page ${page}`)
  }
}
```

```
answer 3
answer 9
in time
page 1
page 2
page 3
```

They combine by nesting: `retry { => with_timeout(limit) { => ask(server) } }`
gives every attempt its own time, the other way round limits all together.

## How they block

Atomics never block. The other primitives keep their state behind an atomic
or a short internal `Mutex` and park a waiting task on a private channel, so
a parked task suspends only itself (tasks are JVM virtual threads).

A task cancelled while parked unwinds (spec §12.5). Anything already handed
to it (a semaphore permit, a write lock) is passed on by a cleanup task.

Every operation below establishes the happens-before edges of spec §12.1.1
that its description names.

## Cost table

| Type / function | Operation | Cost | Notes |
| --- | --- | --- | --- |
| `AtomicI64` | `load`, `store`, `swap`, `compare_and_swap`, `fetch_add`, `fetch_sub`, `increment`, `decrement` | O(1), lock-free | host `AtomicLong` / `atomic.Int64`; wraps on overflow |
| `AtomicI64` | `update(f)` | O(1) per CAS attempt | `f` may run more than once |
| `AtomicBool` | `load`, `store`, `swap`, `compare_and_swap` | O(1), lock-free | host `AtomicBoolean` / `atomic.Bool` |
| `AtomicRef T` | `load`, `store`, `swap`, `compare_and_swap` | O(1), one short lock | CAS compares by identity (`same`) |
| `AtomicRef T` | `update(f)` | O(1) + `f`, lock held | `f` must not block |
| `WaitGroup` | `add`, `done`, `count` | O(1), one atomic | reaching zero wakes waiters: O(waiters) |
| `WaitGroup` | `wait` | O(1) when zero, else parks | reusable after zero |
| `WaitGroup` | `run(f)` | O(1) + one task | `done` runs even if `f` raises |
| `Semaphore` | `acquire`, `release`, `try_acquire`, `available` | O(1) amortized, one short lock | FIFO handoff to waiters |
| `Semaphore` | `with_permit(f)` | O(1) + `f` | releases on raise |
| `RwLock` | `read_lock`, `read_unlock`, `try_read_lock` | O(1) amortized, one short lock | writer-preferring |
| `RwLock` | `write_lock`, `try_write_lock` | O(1) amortized | FIFO among writers |
| `RwLock` | `write_unlock` | O(1), O(readers) when it admits queued readers | queued readers go before the next writer |
| `Once` | `call(f)` | O(1) (one atomic load) after the first call | a raising `f` still counts as done |
| `Lazy T` | `get` | O(1) after initialization | a raising init is retried by the next `get` |
| `Barrier` | `wait` | O(1); the last arrival wakes O(parties) | cyclic; one leader per round |
| `pause(d)` | | suspends the task for `d` | |
| `after(d)` | | one short-lived task | channel gets one `Instant`, then closes |
| `Ticker` | `new`, `stop` | one task for the ticker's life | drops ticks for slow readers; `stop` closes `ticks` |
| `value_timeout(f, d)` | | one `await` | `TimeoutError` does not cancel `f` |
| `receive_timeout(ch, d)` | | one `await` | `ChannelTimeout` after `d` |
| `await_all(fs)` | | O(n) + waiting | first error by position, after all finish |
| `first_finished(fs)` | | O(n), one watcher task per future | raises `EmptyTaskList` on `[]` |
| `parallel_map(xs, w, f)`, `try_parallel_map` | | O(n) calls, O(w) tasks, O(n / chunk) atomic claims | input order kept; the first error cancels the rest |
| `with_tasks(f)` | | one task for the block, plus waiting | first error in time, after all have ended |
| `TaskGroup` | `run(f)` | O(1) amortized + one task, one short lock | raises `TaskGroupEnded` after the end |
| `TaskGroup` | `cancel` | O(tasks) | the block goes on |
| `with_timeout(d, f)` | | one task | cancels `f`, does not wait for it |
| `retry(f)`, `retry(options, f)` | | calls plus the waits between them | returned errors only; a raised one passes through |
| `RateLimiter` | `acquire`, `try_acquire`, `reserve` | O(1), one short lock | turns in order of arrival |

Timers (`Await.sleep`, and everything built on it) have millisecond
resolution; a positive sub-millisecond remainder rounds up.

## Errors

- `WaitGroupNegative`: `add` would take the counter below zero (the counter
  is left unchanged).
- `RwLockUnlocked`: `read_unlock` or `write_unlock` without the lock held.
- `TimeoutError { timeout }`: returned by `value_timeout` and `with_timeout`.
- `TaskGroupEnded`: raised by `run` on a group kept after its `with_tasks`.
- `ChannelTimeout` (spec §12.7): returned by `receive_timeout`.
- `EmptyTaskList`: raised by `first_finished([])`.
