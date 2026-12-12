# Original Phase 7A.3 — Verified Leakage Reduction and Partition Impact

**Date:** December 8, 2026  
**Status:** PARTIALLY READY

## Artifact-aware verification

Added the explicit authenticated endpoint:

```text
POST /api/v1/impact-metrics/{dataset_id}/verify
{"repair_operation_id":"..."}
```

The endpoint requires an owned dataset and a completed repair operation
belonging to that dataset. It invokes the existing selected-lineage resolver,
which verifies explicit parent relationships and original/ancestor/output
hashes and rejects missing, corrupt, cyclic, or inconsistent lineage. CSV
and XLSX inspection remains bounded to 32 MiB and 500,000 rows per artifact.
No original-artifact fallback is used for a selected repair.

The service requires persisted confirmed `analysis_columns` configuration.
It invokes the production exact-duplicate, target, entity, temporal, and
partition-contamination detector implementations on the actual original and
selected output frames. Because those existing detector functions commit
findings, execution takes place in a temporary in-memory SQLite store with a
minimal isolated dataset record. It does not create, overwrite, or resolve
historical application findings. Persisted verification contains aggregate
counts, artifact hashes, operation lineage, configuration digest, and
applicability summaries; raw finding evidence, row contents, private paths,
and entity values are not returned.

Detector-level before/after totals and high-severity totals are recorded.
Comparable net finding reduction is calculated only over detectors applicable
to both artifacts with matching effective detector-configuration identities:
`(comparable_before - comparable_after) / comparable_before`. It can be
negative and is undefined for a zero baseline. Detector configuration and
applicability differences are represented rather than treated as clean
results.

Exact verified-resolved and newly introduced finding counts remain
unavailable. Existing evidence for all detectors does not provide stable
cross-artifact finding identities; aggregate count changes are not treated as
record-level finding matches. Actual after-scan totals are exposed as residual
detections. A detector whose configured field is missing is not considered a
verified resolution.

Evidence is stored separately in the existing impact-history JSON column as
`analysis_verification`, alongside the six legacy metric keys. The GET impact
route removes the evidence-only key from the legacy `metrics` response and
includes a verification only when dataset, selected operation, original
hash, and repaired hash match. No migration or new dependency was introduced.

## Partition impact

For selected, verified artifact pairs with a configured partition column,
impact reports actual before/after record counts; normalized arbitrary-label
partition counts and proportions; missing partition-label counts; and
configured target-class counts within partitions.

When the selected private identity sidecar chain verifies completely, retained
rows are aligned to original ordinals and actual old/new partition labels are
compared. This supports retained-in-place counts, reassigned record counts,
and transition counts for arbitrary labels. Without complete identity
evidence, transition values remain unavailable and are not estimated from
aggregate partition counts.

Per-partition removed/quarantined dispositions, cross-partition entity and
duplicate contamination, and temporal/group partition integrity are not
fully implemented in this increment. Composition is descriptive and is not
a clean-partition claim.

## Record identity validation and compatibility

Existing Phase 7A.2 identity generation, sidecar persistence, selected-branch
accounting, and artifact/lineage checks were preserved. The existing impact
path validates sidecar path containment, sidecar hash and canonical digest,
dataset/operation/parent/artifact bindings, mapping cardinality, identity
uniqueness, original-ordinal bounds, and removed/affected/quarantine
membership. Sidecar inspection is size- and row-bounded. Historical repairs
without reliable mappings remain readable with explicit identity
unavailability; no historical identities are synthesized.

This continuation did not complete the requested exhaustive adversarial test
matrix for malformed/corrupt sidecars, all cross-owner references, invalid
lineage cycles, ambiguous mappings, and all resource boundaries. The
previously identified Phase 7A.2 hardening status therefore remains
**PARTIALLY READY**.

## Validation and safeguards

The consolidated focused selection covered impact, duplicate/entity/target/
temporal detectors, generalized detector configuration, detector evidence,
partition distribution, remediation plans, repair service, quarantine,
repair API, combined repair, and leakage API:

```text
188 passed, 0 failed, 184 warnings
```

Warnings are existing framework/dependency deprecations. Changed Python files
passed AST parsing and scoped `git diff --check`. `python -B` and
`PYTHONDONTWRITEBYTECODE=1` were used to prevent additional bytecode changes.
Tests used disposable SQLite and fixture-owned temporary artifact storage.
Protected `backend/test.db` and `backend/dataleakguard_dev.sqlite`, backups,
credentials, and existing user datasets/models/repair artifacts were not
accessed. No Docker, browser E2E, frontend build, full backend suite, or
manual verification was performed.

## Readiness and follow-up

- **Phase 7A.2 validation: PARTIALLY READY** — broader adversarial identity,
  lineage, ownership, and boundary coverage remains outstanding.
- **Phase 7A.3: PARTIALLY READY** — explicit artifact scans and comparable
  detector aggregates plus descriptive partition impact are implemented;
  stable cross-artifact finding matching, exact verified resolution/new
  finding counts, complete partition integrity, and per-partition
  dispositions remain outstanding.
- **Overall Phase 7A: PARTIALLY READY.**
- **Phase 7B:** persist bounded integrity-protected local prediction,
  aligned-target, and original-record identity evidence; recompute metrics
  on verified matched-record intersections; finish scientific compatibility
  and metric-direction analysis.
- **Phase 7C:** implement the premium impact workspace using actual
  status/value/reason/evidence fields without coercing unavailable to zero.
- **Phase 7D:** integrate only verified impact evidence into assurance
  reporting.

No Phase 7B, 7C, or 7D implementation is claimed by this update.

### Final backend closure follow-up — December 8, 2026

The subsequent closure pass adds semantic matching for supported detector
findings using verified original record identities, with separate
resolved/matched-residual/new counts and explicit partial/unavailable states.
It also adds per-original-partition retained, reassigned, removed and
quarantined accounting from validated identity dispositions. Sidecar parsing
now rejects duplicate JSON keys/non-finite values and validates parent
operation/hash and bounded row/ordinal metadata. These changes do not close
the full adversarial or partition-integrity matrix; Phase 7A remains
**PARTIALLY READY**. See
`update.d/2026-12-08-original-phase-7a-7b-final-backend-closure.md`.
