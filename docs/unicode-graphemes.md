# Unicode graphemes and sized cursors

The text package implements Unicode 16 extended grapheme clusters in shared
Able source. Grapheme counts, raw/wrapped cursors and empty-delimiter splitting
use one boundary function. Scalar counts and byte counts remain distinct.
Grapheme byte arrays are independent snapshots.

`tools/generate_graphemes.py --unicode-data DIRECTORY` regenerates the private
property classifiers from GraphemeBreakProperty.txt, emoji-data.txt and
DerivedCoreProperties.txt. The generator rejects inputs with different hashes.
`src/text/unicode_grapheme_sources.json` records the official URLs, hashes and
generator identity; `src/text/unicode.LICENSE.txt` supplies the license. The
state machine follows UAX #29 revision 45. Classifiers use primitive decision
trees and algorithmic Hangul syllable categories, without allocating a table
per call. Regeneration reproduces all frozen outputs.

`SizedIterator T : Iterator T` adds a non-consuming `size() -> u64` capability.
All six byte/scalar/grapheme cursor implementations support it. Repeated size
queries preserve the cursor; close makes the remaining count zero. Scalar and
grapheme size scan remaining bytes without cloning them. Ordinary generators
do not automatically implement this additional capability.

Public `String.bytes/chars/graphemes` signatures still return ordinary
Iterator, preserving the current API while the language decision is pending.
An explicit checked cast to SizedIterator exposes size today. Returning
SizedIterator directly would preserve value upcasts but change exact stored
function types because v12 function types are invariant. Separate sized helper
methods are the alternative presented to the maintainer; neither API change
has been assumed approved.

`tests/text/graphemes_smoke.test.able` covers combining marks, emoji/flags,
Hangul, controls, empty strings, remaining counts and base conversion. The main
Able repository's shared exec fixture adds byte snapshot and byte/scalar cursor
checks. Its `v12/graal/check_source_graphemes.py` independently checks every one
of the 1,093 Unicode 16 break cases through both checked Go modes and GraalVM,
including actual cluster strings, byte lengths, split, size, exhaustion and close.

The external library checkout contained unrelated work before this change.
Only iteration/string source, new Unicode helper/data/provenance/license files,
the generator, focused smoke test and this note belong to this tranche.
Historical in-tree stdlib snapshots remain read-only. See the main repository's
`v12/design/graalvm-canonical-text-iterators.md` for runtime changes, validation
boundaries and the remaining full-v12/performance work.
