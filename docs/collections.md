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
| `Heap T` | mutable | smallest first, or as told to `new_with` (`pop`) | `T: Ord`, or none with `new_with` | priority queues, top-k |
| `HashMap K V` | mutable | insertion (current JVM) | `K: Hash + Eq` | lookups by key |
| `HashSet T` | mutable | insertion (current JVM) | `T: Hash + Eq` | membership, de-duplication |
| `OrderedMap K V` | mutable | insertion, can be changed | `K: Hash + Eq` | a map whose order matters: move entries, take from either end |
| `LruCache K V` | mutable | least recently used first | `K: Hash + Eq` | remembering the last `limit` results |
| `Counter T` | mutable | insertion | `T: Hash + Eq` | how often each item occurs, the commonest first |
| `UnionFind T` | mutable | insertion | `T: Hash + Eq` | groups that grow together: what is connected to what |
| `BitSet` | mutable | ascending | small non-negative `i64` | dense integer sets |
| `LazySeq T` | mutable cache | source order | - | memoizing an expensive or endless iterator |
| `Vector T` | persistent | insertion (indexed) | - | an immutable Array; build with `VectorBuilder` |
| `List T` | persistent | insertion | - | stacks; recursive head/tail processing |
| `PersistentQueue T` | persistent | FIFO | - | an immutable queue (worst-case bounds) |
| `PersistentMap K V` | persistent | unspecified | `K: Hash + Eq` | an immutable HashMap; build with `PersistentMapBuilder` |
| `PersistentSet T` | persistent | unspecified | `T: Hash + Eq` | an immutable HashSet |

`TreeMap`, `TreeSet` and `PersistentSortedSet` (ordered by key) are covered
in the *Sorted collections* section.

## Operations on every collection

Every collection is `Iterable`, and the sequences and sets are also
`Enumerable`. The operations are written once, so
they cost the same everywhere, plus the collection's own cost to visit its
elements (O(n) for all of them) and, for eager transforms, to build the
result.

What to import:

| To call | on | import |
|---|---|---|
| `map`, `filter`, `filter_map`, `flat_map` and anything in the table below except the eager rows (`fold`, `max_by`, `group_by`, `sorted_by`, `lazy`, ...) | anything, ranges and maps included | nothing |
| the eager rows (`take`, `zip`, `enumerate`, ...) and `sort`, `insert`, `slice`, ... | an array | `import able.collections.array` |
| `get`, `set`, `keys`, `map_values`, ... | a `HashMap` or a `#{...}` literal | `import able.collections.hash_map` |

`map`, `filter`, `filter_map` and `flat_map` run at once and give an array. A
sequence or a set (`Enumerable`) gives a collection of its own kind, and an
iterator, such as the one of `lazy()`, gives a lazy one:

```able
import able.collections.hash_set.{HashSet}

fn main() -> void {
  print((1..5).map { n => n * n })                       ## [1, 4, 9, 16, 25]
  print(12.down_to(1).filter { n => n % 5 == 0 })        ## [10, 5]
  print((1..1_000_000_000).lazy().map { n => n * 2 }.take(2).to_array())  ## [2, 4]
  print(#{ "ann": 31, "bob": 27 }.map { entry => entry.key })             ## [ann, bob]
  print(HashSet.from([1, 2, 3]).map { n => n % 2 })                      ## {1, 0}
}
```

A long range, or one whose results are not all needed, is for `lazy()`, which
has every operation of the table and keeps no array between the steps.

The names a program writes itself are imported by name:
`import able.collections.hash_set.{HashSet}`.

| Group | Operations | Cost |
|---|---|---|
| Lazy adapters (`xs.lazy()` / any `Iterator`) | `map filter filter_map flat_map take drop take_while drop_while zip enumerate chain step_by scan inspect chunks windows` | O(1) to create; O(1) per element pulled (`chunks`/`windows` O(size) per chunk) |
| Lazy de-duplication | `distinct`, `distinct_by(key)` | O(1) expected per element; O(distinct) space |
| Eager transforms (`Enumerable`, keep the collection type) | `map filter filter_map flat_map take drop take_while drop_while chain step_by scan distinct distinct_by` | O(n) elements visited, each added with the target's `extend` (see below) |
| Eager reshaping (return Arrays) | `enumerate zip chunks windows` | O(n) |
| Terminal, fallible | `try_map(f: T -> !U) -> !Array U` | O(n); stops at the first error |
| Terminal | `fold reduce count sum product min max min_by max_by min_with max_with join to_array collect` | O(n) |
| Searches (stop early) | `find any all position` | O(index of the first match) |
| Sorting into a new Array | `sorted` (`T: Ord`), `sorted_by(key)`, `sorted_with(compare)` | O(n log n), stable |
| The other way round, in a new Array | `reversed` | O(n) |
| Terminal, last element | `last` | O(n); Array, Vector and Deque answer it in O(1) |
| Grouping | `group_by(key) -> HashMap K (Array T)`, `count_by(key) -> HashMap K i64`, `partition(pred) -> Partition T` | O(n) expected / O(n) |
| Free function | `unzip(pairs) -> Pair (Array A) (Array B)` | O(n) |

Most lazy adapters are small structs whose `next()` pulls from the source,
so a long chain costs a few calls per element. The terminal operations that
visit every element (`each`, `fold`, `reduce`, `count`, `sum`, `product`,
`min`, `max`, `last`, `to_array`, `collect`) instead go through
`Iterator.each_remaining`, which `map`, `filter`, `filter_map`, `inspect`
and the array and range iterators override to push each element straight
through the chain in one loop: no per-element `next` call or
`T | IteratorEnd` value per stage. `flat_map`, `chunks`,
`windows`, `distinct` and `distinct_by` are generator literals, which cost
noticeably more per element on the JVM. `chain(other)` creates `other`'s
iterator when it is called.

`_by` operations take a key function (`min_by { p => p.age }`); `_with`
operations take a comparator returning `Ordering`
(`min_with { a, b => a.age.cmp(b.age) }`). `Ordering` has `reverse` and
`then`, so a comparator can say several keys and directions:

```able
import able.text.string

fn main() -> void {
  counts := "the cat and the dog and the bird".split_whitespace().count_by { word => word }
  commonest := counts.sorted_with { a, b => b.value.cmp(a.value).then(a.key.cmp(b.key)) }
  for { key, value } in commonest.lazy().take(3) { print(`${value} ${key}`) }
}
```

Cost of one `extend` (what an eager transform pays per element): Array,
Deque, Queue O(1) amortized; Vector O(log32 n) (but Vector's own `map` and
`filter` build in place, O(1) amortized per element); HashSet O(1) expected;
PersistentSet, PersistentMap and PersistentQueue O(log32 n); `List` **O(n)**, because it
appends to a singly linked list, so eager transforms on a List are O(n^2)
(build with `List.from(xs.lazy()...)` instead, which is O(n)).

## Copies

`xs.clone()` gives you your own copy, of the collection and of all that is in
it: whatever you change in one, the other stays the same. The items need `Clone`.
`xs.clone_shallow()` gives a new collection with the same items; it asks nothing
of them. Every mutable collection has both.

```able
import able.std.*

fn main() {
  rows := [[1, 2], [3]]
  own := rows.clone()
  own[0]!!.push(9)
  print(rows)
  shallow := rows.clone_shallow()
  shallow[0]!!.push(9)
  print(rows)
}
```

```
[[1, 2], [3]]
[[1, 2, 9], [3]]
```

A clone of a map clones the keys too, and keeps the order, the limit (LruCache)
and the comparison (Heap) of the original. Iterators and `LazySeq` have no
`clone`: they hold a running iteration. A persistent collection never needs
`clone_shallow`: hand out the collection itself.

## Sequences

| Operation | Array | Vector (persistent) | List (persistent) | Deque | LinkedList |
|---|---|---|---|---|---|
| `len`, `is_empty` | O(1) | O(1) | O(1) | O(1) | O(1) |
| index `get(i)` / `xs[i]` | O(1) | O(log32 n) | O(i) | - | - |
| `set(i, v)` | O(1) | O(log32 n), new vector | - | - | - |
| `update(i, f)` | - | O(log32 n), new vector | - | - | - |
| `first` | O(1) | O(log32 n) | O(1) | O(1) | O(1) |
| `last` | O(1) | O(1) | O(n) | O(1) | O(1) |
| append | `push` O(1) amortized | `push` O(log32 n) | `push` O(n) | `push_back` O(1) amortized | `push_back` O(1) |
| prepend | `insert(0, v)` O(n) | `insert(0, v)` O(n) | `prepend` O(1) | `push_front` O(1) amortized | `push_front` O(1) |
| remove last | `pop` O(1) | `pop` O(log32 n) | - | `pop_back` O(1) | `pop_back` O(1) |
| remove first | `remove_at(0)` O(n) | `remove_at(0)` O(n) | `tail` O(1) | `pop_front` O(1) | `pop_front` O(1) |
| insert / remove at i | `insert`, `remove_at` O(n - i) | `insert`, `remove_at` O(n) | - | - | next to a node O(1) |
| `slice(start, end)`, `take(k)`, `drop(k)` | O(k) copy | `take`, `slice(0, k)`: O(log32 n), shared; others O(k) | - | - | - |
| `concat(other)` | O(n + m); `push_all` in place O(m) amortized | O(m): pushes `other` in place | O(n) | - | - |
| `map`, `filter` | O(n) | O(n), built in place | O(n) (`List.from(xs.lazy()...)`) | O(n) | - |
| iteration | O(1) per element | O(1) per element (a leaf at a time) | O(1) per element | O(1) per element | O(1) per element |
| `from(items)` | O(n) | O(n) (VectorBuilder) | O(n) | O(n) | O(n) |
| `==`, `hash`, `to_string` | O(n) | O(n) (shared leaves skipped by `==`) | O(n) | O(n) | O(n) |

Vector is a 32-way trie of full 32-element leaves plus a tail of up to 32
elements (Clojure's and Scala's design): `push` copies the tail, and every
32nd push copies one root-to-leaf path; `set` copies one path (about
`log32 n` nodes of up to 32 slots, plus the leaf); `take` shares every full
leaf before the cut. Its `insert`, `remove_at`, `concat`, `drop` and
slices not starting at 0 copy elements rather than share them; a
relaxed radix balanced (RRB) trie would make them O(log n) and is not
implemented. `VectorBuilder` (`VectorBuilder.new()`, or `v.builder()` to
start from a vector) changes nodes it owns in place: `push` is O(1)
amortized and `set` O(log32 n), and `finish()` returns the vector in O(1)
(plus a copy of the tail); the builder may continue afterwards without
changing the vectors it returned. Vector also implements `Index`
(`v[i]` returns `!T`), `Clone` (O(n), or itself in O(1) for items that never change) and `Display` (`[a, b]`).

Array also has, all in place unless noted:

| Operation | Cost |
|---|---|
| `sort()` (`T: Ord`), `sort_by(key)`, `sort_with(compare)` | O(n log n), stable (merge sort; O(n) on sorted input); O(n) extra space |
| `is_sorted()` | O(n) |
| `binary_search(v) -> ?i64`, `binary_search_by(target, key)` | O(log n); the first equal element |
| `partition_point(pred) -> i64` | O(log n); the insertion point |
| `reverse`, `fill`, `retain(pred)`, `dedup()` | O(n) |
| `contains`, `index_of`, `last_index_of` (`T: PartialEq`) | O(n) |
| `swap(i, j)` | O(1) |
| `truncate(len)` | O(removed) |
| `slice(start, end)`, `split_at(i)` | O(copied); new arrays |
| `push_all(items)` | O(m) amortized |
| `clone()` (`T: Clone`) | O(n), items cloned too; one copy of the memory for numbers, strings and the like |
| `clone_shallow()` | O(n), the same items; one copy of the memory |

What changes the array and what gives a new one come in pairs:

| in place | a new array |
|---|---|
| `sort`, `sort_by`, `sort_with` | `sorted`, `sorted_by`, `sorted_with` |
| `reverse` | `reversed` |
| `random.shuffle(xs)` | `random.shuffled(xs)` |
| `retain(pred)` | `filter(pred)` |
| `push_all(items)` | `concat(items)` |
| `truncate(n)` | `take(n)` |
| `dedup` | `distinct`, which also drops repeats that are apart |

The ones that give a new array work on every sequence:

```able
import able.std.*

fn main() {
  words := ["pear", "fig", "apple"]
  print(words.sorted())
  print(words.reversed())
  print((1..3).reversed())
  words.reverse()
  print(words)
}
```

```
[apple, fig, pear]
[apple, fig, pear]
[3, 2, 1]
[apple, fig, pear]
```

Out-of-range indexes give `IndexError` (`set`, `insert`, `remove_at`,
`swap`, `slice`, `split_at`) or `nil` (`get`).

`LazySeq T` pulls from its source on demand and caches: `get(i)` is O(1)
once element `i` has been pulled; `len` and `to_array` pull everything;
`tail` copies the cached part, O(cached).

## Queues and heaps

| Operation | Queue | PersistentQueue | Heap |
|---|---|---|---|
| add | `enqueue` O(1) amortized | `enqueue` O(log32 n) worst case | `push` O(log n) amortized |
| remove | `dequeue` O(1) | `dequeue` O(log32 n) worst case | `pop` (smallest) O(log n) |
| `peek` | O(1) | O(log32 n) | O(1) |
| `len` | O(1) | O(1) | O(1) |
| `from(items)` | O(n) | O(n) | O(n) (bottom-up heapify) |

PersistentQueue (Clojure's design) reads a front Vector from an index and
pushes onto a rear Vector; when the front runs out the rear becomes the
front in O(1). No operation is amortized, so the bounds hold however often
an old version is dequeued again. Dequeued elements stay reachable until
the front Vector runs out, so a queue holds at most about twice its peak
size. There is no persistent deque yet: a two-ended version of this
design would need an O(n) rebalancing step whose amortized bound does not
survive reuse of old versions.

## Maps

| Operation | HashMap (mutable) | PersistentMap |
|---|---|---|
| `get`, `contains` | O(1) expected | O(log32 n) |
| `get_or(k, fallback)` | O(1) expected | O(log32 n) |
| `set` | O(1) expected, amortized | O(log32 n), new map |
| `remove` | O(1) expected | O(log32 n), new map |
| `update(k, f: ?V -> V)` | O(1) expected | O(log32 n), new map |
| `get_or_default(k)`, `get_or_insert_with(k, make)` | O(1) expected | - |
| `merge(other: Iterable, combine)` | O(m) expected | O(m log32 n), built in place |
| `set_all(entries)` | O(m) expected | `concat(other)` |
| `merge_with(other, combine)`, `concat(other)` | - | O(n + m) worst case, shared subtrees O(1) |
| `intersection(other)`, `difference(other)` (by key) | - | O(n + m) worst case, shared subtrees O(1) |
| `retain(pred)` (in place) / `filter(pred)` (new map) | O(n) expected / O(n) expected | - / O(n), unchanged subtrees shared |
| `map_values(f)` | O(n) expected | O(n), same shape, no hashing |
| `keys()`, `values()` (lazy), iteration | O(1) to start, O(1) amortized per entry | O(1) amortized per entry |
| `from(entries)` | O(n) expected | O(n log32 n), built in place |
| `==` | O(n) expected | O(n); O(1) per shared subtree |
| `len`, `is_empty` | O(1) | O(1) |
| `clear` | O(capacity) | - |

Maps iterate `MapEntry K V` values (`entry.key`, `entry.value`). On the JVM,
HashMap entries, keys, values and HashSet members currently follow insertion
order. An iterator starts when you create it. It skips entries removed
before their turn, sees updates when it reaches an entry, and ignores
later insertions, including a removed key added back. The same rules
apply to `each` from the start of the call.

The `Map` interface (`able.collections.map`) defines `get_or`, `get_or_default`,
`get_or_insert_with`, `update`, `retain`, `set_all` and `merge` once, in terms of `get`, `set`, `remove` and
iteration, so every mutable map has them; generic code can take
`M: Map K V` (and iterate its entries for keys or values). The usual
counting idiom:

```able
counts.update(word) { n => (n or { 0 }) + 1 }
```

Several values for one key need no type of their own:

```able
import able.collections.array
import able.collections.hash_map.{HashMap}

fn main() -> void {
  tags: HashMap String (Array String) := HashMap.new()
  for { first::tag, second::post } in ["able", "jvm", "able"].zip(["Intro", "Speed", "Types"]) {
    tags.get_or_default(tag).push(post)
  }
  print(tags.get_or("able", []))
  print(tags.get_or("go", []))
}
```

`get_or_default(key)` gives the value of the key. If there is none yet, it first
stores the default of the value's type: an empty array, map or set, 0, `""`, or
what `impl Default` says for a type of your own. `get_or_insert_with(key) { => ... }`
stores what the function gives; `get` and `get_or` store nothing.

```
[Intro, Types]
[]
```

If the items are all there already, `posts.group_by { post => post.tag }` does it.

PersistentMap is a CHAMP hash trie (compressed hash array mapped prefix
trie): each node holds its own entries and its child nodes in separate
arrays chosen by two 32-bit bitmaps over five bits of the key's 64-bit
hash, so a lookup is at most about seven array reads for 10^9 keys. An
update copies the O(log32 n) nodes on its path and shares the rest; keys
and values are shared, never cloned (`K` needs only `Hash + Eq`). Keys
whose 64-bit hashes are equal share a collision bucket at the bottom.

The trie's shape depends only on its keys, so two maps that are versions
of each other share most nodes, and `==`, `merge_with`, `concat`,
`intersection`, `difference` and PersistentSet's set operations walk the
two tries together and reuse whole subtrees: combining a map with a
slightly changed copy of itself costs about the size of the change. These
whole-map operations assume both maps hash the same way; a map keeps the
`Hash` it was built with, and when `other` was built with a different one
(`using`), they fall back to one lookup or update per entry.

`PersistentMapBuilder` (`PersistentMapBuilder.new()`, or `m.builder()` to
start from a map) changes the nodes it owns in place, so building n
entries costs O(n log32 n) time with about n/16 node allocations instead of
one path copy per entry; `finish()` returns the map in O(1). `from`,
`merge` and PersistentSet's `from` use it. Conversions: `HashMap.from(m)`
and `PersistentMap.from(hash_map)` (both take any iterable of entries);
`m.to_array()` and the other terminal operations come from `Iterable`.
PersistentMap also implements `Clone` (O(n), or itself in O(1) when keys and
values never change), `Default`, `Extend`
(an entry), `PartialEq`/`Eq`, `Hash` and `Display` (`{k: v, ...}`).

### OrderedMap, LruCache and Counter

An `OrderedMap` is a hash map and a linked list: it promises the order of
insertion, and can change it.

```able
import able.collections.lru_cache.{LruCache}
import able.collections.ordered_map.{OrderedMap}

fn main() -> void {
  tabs: OrderedMap String i64 := OrderedMap.new()
  for { index, value } in ["mail", "news", "docs"].lazy().enumerate() { tabs.set(value, index) }
  tabs.move_to_first("docs")
  tabs.set("mail", 7)
  print(tabs)
  print(tabs.pop_last()!!.key)

  pages: LruCache String String := LruCache.new(2)
  for name in ["a", "b", "a", "c"] { pages.get_or_insert_with(name) { => `page ${name}` } }
  print(pages.contains("b"))
}
```

```
{docs: 2, mail: 7, news: 1}
news
false
```

| Operation | OrderedMap | LruCache |
|---|---|---|
| `get`, `set`, `remove`, `contains`, and the rest of `Map` | O(1) expected | O(1) expected; `get` and `set` make the key the most recently used |
| `first`, `last`, `pop_first`, `pop_last` | O(1) expected | - |
| `move_to_first`, `move_to_last`, `set_last` | O(1) expected | - |
| `peek(k)` | - | O(1) expected, without using the key |
| iteration | in order; `reversed()` backwards | from the least to the most recently used |

A `Counter` counts. An item that it has not seen has the count 0:

```able
import able.collections.counter.{Counter}
import able.text.string

fn main() -> void {
  words := Counter.from("the cat and the dog and the bird".split_whitespace())
  for { key, value } in words.most_common(2) { print(`${value} ${key}`) }
  print(`${words.get("cow")} cows, ${words.len()} different words of ${words.total()}`)

  stock := Counter.from(["pen", "pen", "ink"])
  sold := Counter.from(["pen", "ink"])
  print(`${stock - sold} ${stock + sold}`)
}
```

```
3 the
2 and
0 cows, 5 different words of 8
{pen: 1} {pen: 3, ink: 2}
```

`add(item)`, `add(item, times)`, `get` and `contains` take O(1) expected;
`most_common` O(n log n). No count is ever negative: taking away the last
occurrence removes the item. `merge` adds what another task has counted.

Compared with a HashMap of `i64` keys (GraalVM, warmed), an OrderedMap of
1000 entries takes 1.0 to 1.2 times as long for a `get`, an LruCache 1.5 to 1.7
times, and a Counter as long as counting in the HashMap by hand. With 100,000
entries memory decides: about 2.5 and 6 times for a random `get`, which then
touches one and three more places.

### UnionFind

```able
import able.collections.union_find.{UnionFind}

fn main() -> void {
  network: UnionFind String := UnionFind.new()
  network.union("ann", "bob")
  network.union("cid", "dan")
  network.union("bob", "cid")
  network.add("eve")
  print(network.connected("ann", "dan"))
  print(`${network.group_count()} groups: ${network.groups()}`)
}
```

```
true
2 groups: [[ann, bob, cid, dan], [eve]]
```

`union`, `connected` and `group_size` take O(1) expected, amortized; `groups`
O(n) expected. `union` returns false when the two were connected already, which
is all that [Kruskal's algorithm](../examples/cabling.able) needs.

## Sets

| Operation | HashSet (mutable) | PersistentSet | BitSet (mutable) |
|---|---|---|---|
| `contains` | O(1) expected | O(log32 n) | O(1) |
| `add` | O(1) expected, amortized; returns true if new | O(log32 n), new set | O(1) amortized (grows to the largest value) |
| `remove` | O(1) expected | O(log32 n), new set | O(1) |
| `len` | O(1) | O(1) | O(words + n) |
| `union` | O(n + m) expected (copies the receiver) | O(n + m) worst case; shared subtrees O(1) | O(words) |
| `intersection` | O(min(n, m)) expected | O(n + m) worst case; shared subtrees O(1) | O(words) |
| `difference` | O(n) expected | O(n + m) worst case; shared subtrees O(1) | O(words) |
| `symmetric_difference` | O(n + m) expected | O(n + m) | O(words) |
| `is_subset`, `is_superset` | O(n) / O(m) expected | O(n + m), O(1) for a set and itself | O(words) |
| `from(items)` | O(n) expected | O(n log32 n), built in place | O(n + words) |
| iteration, `==` | O(n) | O(1) amortized per value; `==` O(1) per shared subtree | O(words) |
| `is_disjoint` | O(min(n, m)) expected | O(min(n, m) log32 max) | O(words) |

`words` is `largest value / 64 + 1`. The set operations return new sets
and leave both operands unchanged. The `Set` interface
(`able.collections.set`) supplies `is_subset`, `is_superset` and
`is_disjoint` for any set in terms of `contains`; the concrete sets above
answer them faster. In place a mutable set changes with `add_all(items)`,
`remove_all(items)` and `retain(pred)`, one `add` or `remove` per value.

`PersistentSetBuilder` (or `set.builder()`) adds values in place, like
`PersistentMapBuilder`. PersistentSet's set operations share subtrees as
described under Maps, and return the receiver itself when the result
equals it (`a.union(b)` when `b` adds nothing).

## The persistent premium

Measured on the JVM backend (GraalVM CE, warmed), 10^6 `i64` elements or
keys, from `v12/benchmarks/collections/persistent_vector` and
`persistent_map` in the language repository; times in milliseconds for the
whole phase, with a library-free Go port of the same trie for scale.

| Phase (10^6 operations) | Vector | Array | Go port of Vector |
|---|---|---|---|
| push (one new version each) | 35 | 7 | 88 |
| random get | 25-95 | 3-12 | 60 |
| random set (path copy) | 640 | 7 | 850 |
| iterate | 7 | 1 | 5 |
| build with VectorBuilder | 2 | - | 6 |

| Phase (10^6 operations) | PersistentMap | HashMap | Go port of PersistentMap |
|---|---|---|---|
| insert (one new version each) | 670 | 250 | 1040 |
| get | 280 | 70 | 320 |
| iterate | 34 | ~1300 (before cursor iteration) | 55 |
| remove (one new version each) | 650 | - | 1120 |
| build with PersistentMapBuilder | 380 | - | 330 |
| union of two 10^5-key maps sharing half their keys | 17 | - | 16 |

Rule of thumb: a persistent read costs a few times a mutable one (it
follows about log32 n pointers instead of one), a persistent update copies
a path and costs tens of times a mutable write, and the builders bring
bulk construction close to mutable speed. Prefer the persistent
collections when versions are shared or kept; build them with a builder.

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
| `clone` | O(n), nothing is compared | O(n) | O(n); O(1) (itself) for items that never change | the same |
| `clone_shallow` | O(n) copies the nodes | O(n) | - | - |
| `==`, `hash` | O(n) | O(n) | O(n) | O(n) |
| `to_string` (`Display`) | O(n), `{k: v, ...}` | O(n), `{v, ...}` | O(n) | O(n) |
| `union` | - | O(m log(n + m)) | - | O(m log(n + m)) |
| `intersection`, `difference`, `is_subset` | - | O(n log m) | - | O(n log m), `difference` O(m log n) |

k is the number of entries visited; n and m are the sizes of the receiver and
the other set. The range iterators start with one O(log n) descent and then
step through the leaves in O(1) amortized per entry. Changing a mutable tree
while one of its iterators is in use leaves that iterator's results
unspecified.

`map[key]` is the value, or a `MissingKeyError` when the key is absent;
`map[key] = value` stores one in a mutable map. All maps read this way.

Maps return entries from navigation: `map.floor(k)` is `?MapEntry K V`, so
`map.floor(k)?.key` is the key. Sets return values.

Interfaces: `Iterable`, `Default`, `Extend`, `Clone`, `Eq`/`PartialEq`,
`Hash`, `Display` on all four; `Map` on `TreeMap`; `Set` on `TreeSet`;
`Enumerable` on the two sets.
