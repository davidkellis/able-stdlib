# Concurrency utilities (`able.concurrency`)

`spawn`, `Future`, `Channel`, `Mutex` and `await` are described in spec §12.
This page covers the utilities built on them. Everything is imported from
`able.concurrency`; `Duration` and `Instant` come from `able.time`.

## How they block

Atomics never block. The other primitives keep their state behind an atomic
or a short internal `Mutex` and park a waiting task on a private channel, so
a parked task suspends only itself on every runtime (JVM virtual threads,
the Go serial and goroutine executors). On the Go interpreters `main` is not
a task and cannot block on a channel, so parking from `main` goes through a
helper task (one task spawn per blocking wait; the JVM parks in place).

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
| `pause(d)` | | suspends the task for `d` | needs a task (`await` context) |
| `after(d)` | | one short-lived task | channel gets one `Instant`, then closes |
| `Ticker` | `new`, `stop` | one task for the ticker's life | drops ticks for slow readers; `stop` closes `ticks` |
| `value_timeout(f, d)` | | two helper tasks | `TimeoutError` does not cancel `f` |
| `receive_timeout(ch, d)` | | one `await` | `ChannelTimeout`; needs a task |
| `join_all(fs)` | | O(n) + waiting | first error by position, after all finish |
| `first_finished(fs)` | | O(n), one watcher task per future | raises `EmptyTaskList` on `[]` |
| `parallel_map(xs, w, f)` | | O(n) calls, O(w) tasks, O(n / chunk) atomic claims | input order kept; re-raises `f`'s error |

Timers (`Await.sleep`, and everything built on it) have millisecond
resolution; a positive sub-millisecond remainder rounds up.

## Errors

- `WaitGroupNegative`: `add` would take the counter below zero (the counter
  is left unchanged).
- `RwLockUnlocked`: `read_unlock` or `write_unlock` without the lock held.
- `TimeoutError { timeout }`: returned by `value_timeout`.
- `ChannelTimeout` (spec §12.7): returned by `receive_timeout`.
- `EmptyTaskList`: raised by `first_finished([])`.
