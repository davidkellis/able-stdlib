# Ratio operator protocols

The existing normalized i128-backed Ratio helpers now implement ordinary
Add, Sub, Mul, Div, Neg, Eq and Ord protocols in core/numeric. Ord supplies
partial_cmp as well as cmp, so inherited PartialOrd evidence does not add a
second competing method implementation. Cross-products remain exact in i128;
normalization checks the resulting i64 numerator and denominator.

The main Able repository's 06_12_03 and 06_12_37 shared fixtures exercise these
operations in both checked Go interpreters and GraalVM. Coverage includes
generic Add/Ord evidence, normalization, aliases, ordering, zero denominators,
overflow and minimum numerator negation. The compiler uses its shared nominal
translation rules, without a Ratio-specific lowering branch.

Runtime library snapshot:
/var/tmp/able-graal-ratio-dependent-range-canonical-input
Manifest SHA-256:
c1d4be93b0e597c2c001a574416484d06492743b90f64c258818224c307831f2

The new canonical_ratio performance adapter has an independent Python Fraction
oracle and an equivalent native Go control over the same bounded arithmetic
domain. Full v12 support and universal warmed 1.02x Go remain open. Mixed
Ratio/primitive instances and existing public float-to-Ratio signature questions
are separate work; no new promise is made for those contexts.
