# Guarded BitSet word access

BitSet's internal word reads now use `read_slot` after the existing negative
index, capacity and loop bounds checks. `contains` returns bool and cannot
propagate nil from `Array.get(...)!`; v12 section 11.2.2 requires a propagation
target that accepts the failure value. Keep that language rule intact.

Setting first ensures capacity, reset/contains check word bounds, and iteration
checks its index on every pass. Negative/outside queries still return false;
negative writes and outside resets retain their no-op behavior. The main Able
repository's shared `06_12_36_stdlib_bit_set_bounds` fixture covers word edges
0/63/64/65, negative/outside cases, iteration, flip and clear across both Go
runtimes and GraalVM. The existing BitSet/Heap fixture is unchanged.
