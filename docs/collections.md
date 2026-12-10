# Collections

The standard collections, what each operation costs, and which to choose.

Notation: `n` is the collection's size, `m` the size of the other operand,
`k` the number of elements an operation touches. *Amortized* costs hold over
a sequence of operations (an occasional step is O(n), as when an Array
doubles its storage). *Expected* costs assume a well-distributed `Hash`.
`O(log32 n)` is the depth of a 32-way trie: at most 7 levels for 2^31
elements, so effectively constant. Persistent collections never change:
every "update" returns a new collection that shares most of its structure
with the old one, which stays valid.

## Choosing a collection

| Type | Kind | Order | Requires | Use it for |
|---|---|---|---|---|
| `Array T` | mutable | insertion (indexed) | - | the default sequence; indexing, sorting, appending |
| `Deque T` | mutable | front to back | - | pushing and popping at both ends |
| `Queue T` | mutable | FIFO | - | work queues |
| `LinkedList T` | mutable | insertion | - | O(1) insert/remove next to a node you hold |
| `Heap T` | mutable | smallest first (`pop`) | `T: Ord` | priority queues, top-k |
| `HashMap K V` | mutable | unspecified | `K: Hash + Eq` | lookups by key |
| `HashSet T` | mutable | unspecified | `T: Hash + Eq` | membership, de-duplication |
| `BitSet` | mutable | ascending | small non-negative `i32` | dense integer sets |
| `LazySeq T` | mutable cache | source order | - | memoizing an expensive or endless iterator |
| `Vector T` | persistent | insertion (indexed) | - | an immutable Array |
| `List T` | persistent | insertion | - | stacks; recursive head/tail processing |
| `PersistentQueue T` | persistent | FIFO | - | an immutable queue |
| `PersistentMap K V` | persistent | unspecified | `K: Hash + Eq + Clone`, `V: Clone` | an immutable HashMap |
| `PersistentSet T` | persistent | unspecified | `T: Hash + Eq + Clone` | an immutable HashSet |

`TreeMap`, `TreeSet` and `PersistentSortedSet` (ordered by key) are covered
in the *Sorted collections* section.

## Operations on every collection

Every collection is `Iterable`, and the sequences and sets are also
`Enumerable`. The operations are written once in `able.core.iteration`, so
they cost the same everywhere, plus the collection's own cost to visit its
elements (O(n) for all of them) and, for eager transforms, to build the
result.

| Group | Operations | Cost |
|---|---|---|
| Lazy adapters (`xs.lazy()` / any `Iterator`) | `map filter filter_map flat_map take drop take_while drop_while zip enumerate chain step_by scan inspect chunks windows` | O(1) to create; O(1) per element pulled (`chunks`/`windows` O(size) per chunk) |
| Lazy de-duplication | `distinct`, `distinct_by(key)` | O(1) expected per element; O(distinct) space |
| Eager transforms (`Enumerable`, keep the collection type) | `map filter filter_map flat_map take drop take_while drop_while chain step_by scan distinct distinct_by` | O(n) elements visited, each added with the target's `extend` (see below) |
| Eager reshaping (return Arrays) | `enumerate zip chunks windows` | O(n) |
| Terminal | `fold reduce count sum product min max min_by max_by min_with max_with join to_array collect` | O(n) |
| Searches (stop early) | `find any all position` | O(index of the first match) |
| Terminal, last element | `last` | O(n); Array, Vector and Deque answer it in O(1) |
| Grouping | `group_by(key) -> HashMap K (Array T)`, `partition(pred) -> Partition T` | O(n) expected / O(n) |
| Free function | `unzip(pairs) -> Pair (Array A) (Array B)` | O(n) |

Most lazy adapters are small structs whose `next()` pulls from the source,
so a long chain costs a few calls per element. `flat_map`, `chunks`,
`windows`, `distinct` and `distinct_by` are generator literals, which cost
noticeably more per element on the JVM. `chain(other)` creates `other`'s
iterator when it is called.

`_by` operations take a key function (`min_by { p => p.age }`); `_with`
operations take a comparator returning `Ordering`
(`min_with { a, b => a.age.cmp(b.age) }`).

Cost of one `extend` (what an eager transform pays per element): Array,
Deque, Queue O(1) amortized; Vector O(log32 n); HashSet O(1) expected;
PersistentSet and PersistentMap O(log32 n); `List` **O(n)**, because it
appends to a singly linked list, so eager transforms on a List are O(n^2)
(build with `List.from(xs.lazy()...)` instead, which is O(n)).

## Sequences

| Operation | Array | Vector (persistent) | List (persistent) | Deque | LinkedList |
|---|---|---|---|---|---|
| `len`, `is_empty` | O(1) | O(1) | O(1) | O(1) | O(1) |
| index `get(i)` / `xs[i]` | O(1) | O(log32 n) | O(i) | - | - |
| `set(i, v)` | O(1) | O(log32 n), new vector | - | - | - |
| `first` | O(1) | O(log32 n) | O(1) | O(1) | O(1) |
| `last` | O(1) | O(1) | O(n) | O(1) | O(1) |
| append | `push` O(1) amortized | `push` O(log32 n) | `push` O(n) | `push_back` O(1) amortized | `push_back` O(1) |
| prepend | `insert(0, v)` O(n) | - | `prepend` O(1) | `push_front` O(1) amortized | `push_front` O(1) |
| remove last | `pop` O(1) | `pop` O(log32 n) | - | `pop_back` O(1) | `pop_back` O(1) |
| remove first | `remove_at(0)` O(n) | - | `tail` O(1) | `pop_front` O(1) | `pop_front` O(1) |
| insert / remove at i | `insert`, `remove_at` O(n - i) | - | - | - | next to a node O(1) |
| `from(items)` | O(n) | O(n log32 n) | O(n) | O(n) | O(n) |

Array also has, all in place unless noted:

| Operation | Cost |
|---|---|
| `sort()` (`T: Ord`), `sort_by(key)`, `sort_with(compare)` | O(n log n), stable (merge sort; O(n) on sorted input); O(n) extra space |
| `is_sorted()` | O(n) |
| `binary_search(v) -> ?i32`, `binary_search_by(target, key)` | O(log n); the first equal element |
| `partition_point(pred) -> i32` | O(log n); the insertion point |
| `reverse`, `fill`, `retain(pred)`, `dedup()` | O(n) |
| `contains`, `index_of`, `last_index_of` (`T: PartialEq`) | O(n) |
| `swap(i, j)` | O(1) |
| `truncate(len)` | O(removed) |
| `slice(start, end)`, `split_at(i)` | O(copied); new arrays |
| `push_all(items)` | O(m) amortized |
| `clone()` | O(n) |

Out-of-range indexes give `IndexError` (`set`, `insert`, `remove_at`,
`swap`, `slice`, `split_at`) or `nil` (`get`).

`LazySeq T` pulls from its source on demand and caches: `get(i)` is O(1)
once element `i` has been pulled; `len` and `to_array` pull everything;
`tail` copies the cached part, O(cached).

## Queues and heaps

| Operation | Queue | PersistentQueue | Heap |
|---|---|---|---|
| add | `enqueue` O(1) amortized | `enqueue` O(1) | `push` O(log n) amortized |
| remove | `dequeue` O(1) | `dequeue` O(1) amortized* | `pop` (smallest) O(log n) |
| `peek` | O(1) | O(1) | O(1) |
| `len` | O(1) | O(1) | O(1) |
| `from(items)` | O(n) | O(n) | O(n) (bottom-up heapify) |

\* PersistentQueue keeps a front list and a reversed back list; `dequeue`
reverses the back list when the front runs out. That is amortized O(1)
when each version is dequeued once, but dequeuing the same old version
again repeats the O(n) reversal.

## Maps

| Operation | HashMap (mutable) | PersistentMap |
|---|---|---|
| `get`, `contains` | O(1) expected | O(log32 n) |
| `get_or(k, fallback)` | O(1) expected | O(log32 n) |
| `set` | O(1) expected, amortized | O(log32 n), new map |
| `remove` | O(1) expected | O(log32 n), new map |
| `update(k, f: ?V -> V)` | O(1) expected | O(log32 n), new map |
| `get_or_insert_with(k, make)` | O(1) expected | - |
| `merge(other, combine)` | O(m) expected | O(m log32 n), new map |
| `retain(pred)` (in place) / `filter(pred)` (new map) | O(n) expected / O(n) expected | - / O(n log32 n) |
| `map_values(f)` | O(n) expected | O(n log32 n) |
| `keys()`, `values()` (lazy), iteration | O(n) | O(n) |
| `len`, `is_empty` | O(1) | O(1) |
| `clear` | O(capacity) | - |

Maps iterate `MapEntry K V` values (`entry.key`, `entry.value`). The `Map`
interface (`able.collections.map`) defines `get_or`, `get_or_insert_with`,
`update`, `retain` and `merge` once, in terms of `get`, `set`, `remove` and
iteration, so every mutable map has them; generic code can take
`M: Map K V` (and iterate its entries for keys or values). The usual
counting idiom:

```able
counts.update(word) { n => (n or { 0 }) + 1 }
```

`PersistentMapBuilder` collects entries and builds a map in one pass.

## Sets

| Operation | HashSet (mutable) | PersistentSet | BitSet (mutable) |
|---|---|---|---|
| `contains` | O(1) expected | O(log32 n) | O(1) |
| `add` | O(1) expected, amortized; returns true if new | O(log32 n), new set | O(1) amortized (grows to the largest value) |
| `remove` | O(1) expected | O(log32 n), new set | O(1) |
| `len` | O(1) | O(1) | O(words + n) |
| `union` | O(n + m) expected (copies the receiver) | O(m log32 (n + m)) (shares the receiver) | O(words) |
| `intersection` | O(min(n, m)) expected | O(min(n, m) log32 max) | O(words) |
| `difference` | O(n) expected | O(m log32 n) if m <= n, else O(n log32 m) | O(words) |
| `symmetric_difference` | O(n + m) expected | O((n + m) log32 (n + m)) | O(words) |
| `is_subset`, `is_superset` | O(n) / O(m) expected | O(n log32 m) / O(m log32 n) | O(words) |
| `is_disjoint` | O(min(n, m)) expected | O(min(n, m) log32 max) | O(words) |

`words` is `largest value / 64 + 1`. The set operations return new sets
and leave both operands unchanged. The `Set` interface
(`able.collections.set`) supplies `is_subset`, `is_superset` and
`is_disjoint` for any set in terms of `contains`; the concrete sets above
answer them faster.

`PersistentSetBuilder` collects values and builds a set in one pass.

## Sorted collections

`TreeMap` and `TreeSet` (mutable) and `PersistentSortedMap` and
`PersistentSortedSet` (persistent) keep their keys in ascending `Ord` order.
All four are B+trees from `able.collections.sorted_tree`: entries live in
leaves of 16 to 32 keys, branches hold up to 32 separators, and every leaf is
at the same depth, so a tree of 10^6 entries is about four levels deep. Two
keys are the same key when `cmp` says `Equal`; keys need `Ord` only (not
`Eq`, `Hash` or `Clone`). The sets are the maps with `void` values.

The mutable trees change nodes in place. The persistent trees copy the
O(log n) nodes on the changed path (each up to 33 slots) and share the rest
with the older version, which stays valid and unchanged.

| Operation | `TreeMap K V` | `TreeSet T` | `PersistentSortedMap K V` | `PersistentSortedSet T` |
| --- | --- | --- | --- | --- |
| Kind | mutable | mutable | persistent | persistent |
| Iteration order | ascending key | ascending value | ascending key | ascending value |
| Requirements | `K: Ord` | `T: Ord` | `K: Ord` | `T: Ord` |
| `new`, `default` | O(1) | O(1) | O(1) | O(1) |
| `from(items)` | O(n log n) | O(n log n) | O(n log n) | O(n log n) |
| `len`, `is_empty` | O(1) | O(1) | O(1) | O(1) |
| `get` / `contains` | O(log n) | O(log n) | O(log n) | O(log n) |
| `set` / `add` | O(log n) | O(log n) | O(log n) time and new space | O(log n) time and new space |
| `set_if_absent` | - | - | O(log n) | - |
| `remove` | O(log n) | O(log n) | O(log n) time and new space | O(log n) time and new space |
| `first`, `last` | O(log n) | O(log n) | O(log n) | O(log n) |
| `pop_first`, `pop_last` | O(log n) | O(log n) | O(log n), returns `Popped` | O(log n), returns `Popped` |
| `floor`, `ceiling`, `lower`, `higher` | O(log n) | O(log n) | O(log n) | O(log n) |
| `between(from, until)` (half-open) | O(log n + k) | O(log n + k) | O(log n + k) | O(log n + k) |
| `between_inclusive(from, to)` | O(log n + k) | O(log n + k) | O(log n + k) | O(log n + k) |
| `starting_at(from)` | O(log n + k) | O(log n + k) | O(log n + k) | O(log n + k) |
| `range(start, end)` (inclusive, to `Array`) | - | - | - | O(log n + k) |
| `keys`, `values`, `iterator`, `each` | O(n), O(1) per step | O(n) | O(n), O(1) per step | O(n) |
| `clear` | O(1) | O(1) | - | - |
| `clone` | O(n) copies the nodes | O(n) | O(1) (itself) | O(1) (itself) |
| `==`, `hash` | O(n) | O(n) | O(n) | O(n) |
| `to_string` (`Display`) | O(n), `{k: v, ...}` | O(n), `{v, ...}` | O(n) | O(n) |
| `union` | - | O(m log(n + m)) | - | O(m log(n + m)) |
| `intersection`, `difference`, `is_subset` | - | O(n log m) | - | O(n log m), `difference` O(m log n) |

k is the number of entries visited; n and m are the sizes of the receiver and
the other set. The range iterators start with one O(log n) descent and then
step through the leaves in O(1) amortized per entry. Changing a mutable tree
while one of its iterators is in use leaves that iterator's results
unspecified.

Maps return entries from navigation: `map.floor(k)` is `?MapEntry K V`, so
`map.floor(k)?.key` is the key. Sets return values.

Interfaces: `Iterable`, `Default`, `Extend`, `Clone`, `Eq`/`PartialEq`,
`Hash`, `Display` on all four; `Map` on `TreeMap`; `Set` on `TreeSet`;
`Enumerable` on the two sets.
