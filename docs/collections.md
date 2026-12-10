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
