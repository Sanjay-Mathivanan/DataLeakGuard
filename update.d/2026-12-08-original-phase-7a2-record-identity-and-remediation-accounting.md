# Original Phase 7A.2 — Persistent Record Identity and Exact Remediation Impact

**Date:** December 8, 2026  
**Status:** PARTIALLY READY

## Implementation

### Identity and lineage evidence

Supported newly executed consolidated remediation, individual exact-duplicate
repair, and combined exact-duplicate repair now generate a private versioned
JSON identity sidecar. The stable record key is a digest of the registered
original artifact SHA-256 and that record's zero-based original ordinal.
Different duplicate occurrences therefore remain distinct. Transformations do
not regenerate identity from repaired-file hash, current row order, or mutable
feature values.

Consolidated remediation already supplies verified input-to-output row
positions; those positions preserve retained identities and record affected,
removed, and quarantined dispositions after output verification. The legacy
duplicate paths use validated duplicate evidence's source ordinals and the
actual keep-first transformation. Combined repair verifies output readback,
schema, row count, and transformed content before mapping persistence. Column
exclusion and partition updates preserve row identities and do not count as
row removal. Quarantine is recorded as a disposition on the same identity;
quarantined rows may also be removed from the retained artifact, so
removed/quarantined categories can overlap.

The sidecar is bound to schema version, dataset ID, operation ID, explicit
parent operation, original/parent/output hashes, row counts, retained mapping,
disposition lists, and a canonical evidence digest. Its path is a generated
basename under private processed-artifact storage; the repair record stores
the filename, sidecar SHA-256, digest, and summary counts. Cumulative plans
load and validate the parent's mapping, then retain the same original
identities across artifact hashes. Selected impact walks only the selected
operation's explicit ancestor chain; it rejects invalid lineage and
hash/digest/cardinality/identity/disposition inconsistencies rather than
combining independent branches or substituting the original artifact.

### Exact impact calculations

For a verified selected chain, impact calculates unique affected identities
across operations, final retained identities, distinct removed identities,
distinct quarantined identities, identity coverage, and removal/quarantine
rates. Original and final artifact row counts and net row change remain
independently measured. The operation-level affected-row sum remains a
separate legacy/operational measure and is not substituted for the unique
identity count.

Configured entity identifiers are canonicalized and hashed privately.
Supported single and composite entity columns can contribute unique affected
entity counts across overlapping operations. Missing/ambiguous entity
configuration or incomplete entity values yield an explicit unavailable
metric; row counts are not used as entity counts. Raw record identities and
entity values are not returned in the public impact response.

The versioned impact analysis schema is extended backward-compatibly with
identity evidence status, selected lineage counts, exact row dispositions,
entity impact, coverage, and metric-specific unavailable reasons. Existing
six legacy operational metrics remain unchanged. No database migration or
new dependency was introduced.

## Historical limitations and remaining work

Historical repair records without verified sidecars are not reconstructed
from content similarity, current row positions, or net row-count differences.
They retain supported artifact-level counts, but exact affected/removed/
quarantined identities and entity counts remain unavailable. No historical
artifacts are rewritten.

This implementation covers supported consolidated transformations and the
individual/combined duplicate-removal workflows. It does not add independent
execution support for transformations not currently exposed by those
executors. Historical mapping recovery remains intentionally absent unless
unambiguous verified evidence is available. Further adversarial tests for
sidecar corruption, duplicate/invalid mappings, lineage cycles, cross-owner
access, payload limits, and composite/missing entity configurations remain
needed before READY FOR INTEGRATION.

Phase 7A.3 artifact-aware detector rescans and comparable leakage reduction
remain separate. Phase 7B partition-impact expansion, persisted prediction
identity/target/prediction evidence, verified matched-record metric
recomputation, and complete scientific model comparisons remain outstanding.
Phase 7C frontend redesign and Phase 7D assurance integration are not part
of this change.

## Validation and safeguards

Final focused test command covered:

- `tests/test_remediation_plans.py`
- `tests/test_impact_analysis.py`
- `tests/test_repairs_api.py`
- `tests/test_combined_repair.py`
- `tests/test_repair_service.py`

**Result: 74 passed, 0 failed.** Test isolation used
`DLCV_TEST_DATABASE_URL=sqlite:///:memory:`; per-test database and artifact
storage fixtures were disposable. Scoped `git diff --check` passed. No Docker,
browser E2E, frontend build, external import, persistent database, historical
backup, credential, or existing user artifact was accessed. The protected
database paths appeared as pre-existing dirty-worktree entries in status and
were not opened or touched by this task.

No schema migration or operator migration requirement. Docker is unnecessary
for this service-level identity work and was not run.
