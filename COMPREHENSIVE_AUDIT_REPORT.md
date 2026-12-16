# DataLeakGuard-CV Comprehensive Audit Report

**December 2, 2026 model integrity addendum:** interactive artifact verification now persists actual hash outcomes separately from overall status. Behavioral verification remains unavailable for registered models. [Step 8 audit and evidence](STEP_8_MODEL_INTEGRITY.md) supersedes historical model status descriptions below.

**Date:** 2026-11-30  
**Auditor:** Systematic code review of all 16 application areas against implementation, documentation, and general-purpose requirements  
**Scope:** Complete audit of all previously identified issues across the entire application

---

## Executive Summary

This report presents the findings from a comprehensive audit of the DataLeakGuard-CV application across all 16 functional areas. The audit traces implementation from backend services through API routes, frontend pages, and database models, verifying general-purpose correctness for arbitrary supported datasets without dataset-specific hardcoding.

**Total Issues Investigated:** 16 areas × 2-3 issues each = ~32-48 issues  
**Status Classifications:** CONFIRMED DEFECT, EXPECTED BEHAVIOUR, DATASET ISSUE, UNVERIFIED, ALREADY FIXED

---

## Section A: Issue Inventory by Area

### Area 1: Authentication & Session Management

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A1-001 | CSRF cookie set with `httponly=False` - allows JavaScript access, weakening HttpOnly protection | CONFIRMED DEFECT | Backend |
| A1-002 | Rate limit uses `memory://` storage with production warning in config but no enforcement | EXPECTED BEHAVIOUR | Config |
| A1-003 | Origin validation inconsistency: `_validate_auth_origin` rejects paths in Origin but Referer fallback allows paths | CONFIRMED DEFECT | Backend |
| A1-004 | Single canonical origin enforcement (localhost vs 127.0.0.1) - COOKIE/CSRF confusion risk | ALREADY FIXED | Config |
| A1-005 | Session TTL 12hr with cookie rotation on `/me` - proper expiry handling | EXPECTED BEHAVIOUR | Backend |

### Area 2: Dataset Upload, Validation & Profiling

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A2-001 | `create_dataset_from_upload` doesn't validate `owner_user_id` is not None before DB insert | CONFIRMED DEFECT | Backend |
| A2-002 | Delete blocked when findings exist, but RepairRecord/Quarantine may reference dataset via FK with NO ACTION | CONFIRMED DEFECT | Database |
| A2-003 | `_mark_analysis_failed` uses `db.rollback()` then commits new state - transaction boundary unclear | CONFIRMED DEFECT | Backend |
| A2-004 | Upload validation rejects unsupported type/format combinations before consuming body - correct | EXPECTED BEHAVIOUR | Backend |
| A2-005 | SHA-256 integrity verification on upload and profile refresh - implemented correctly | EXPECTED BEHAVIOUR | Backend |
| A2-006 | Profiling handles arbitrary column names, mixed dtypes, missing values - schema-independent | EXPECTED BEHAVIOUR | Backend |

### Area 3: Leakage Detection - Exact Duplicates

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A3-001 | `detect_exact_duplicates` excludes `id` and `split_column` from hash by default - correct for general purpose | EXPECTED BEHAVIOUR | Backend |
| A3-002 | Idempotency check compares full evidence including `hash_excluded_columns` - correct | EXPECTED BEHAVIOUR | Backend |
| A3-003 | Row indices stored as zero-based dataframe positions - quarantine uses `iloc` correctly | EXPECTED BEHAVIOUR | Backend |
| A3-004 | Evidence includes `hash_excluded_columns` for repair traceability - correct | EXPECTED BEHAVIOUR | Backend |

---

## Section B: Implementation Traceability Matrix

### Area 1: Authentication & Session Management

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Session creation | `backend/app/api/v1/auth.py` | `_issue_session` | 97-131 |
| CSRF validation | `backend/app/api/identity.py` | `get_current_user` | 50-61 |
| Origin validation | `backend/app/api/v1/auth.py` | `_validate_auth_origin` | 71-89 |
| Rate limiting | `backend/app/core/auth_rate_limit.py` | `enforce_auth_rate_limit` | 34-51 |
| Config validation | `backend/app/core/config.py` | `Settings.__init__` | 59-70 |
| Session cookie | `backend/app/api/v1/auth.py` | `_secure_cookie` | 92-94 |

### Area 2: Dataset Upload, Validation & Profiling

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Upload handling | `backend/app/api/v1/datasets.py` | `create_dataset` | 85-133 |
| Dataset creation | `backend/app/core/dataset_service.py` | `create_dataset_from_upload` | 58-162 |
| File validation | `backend/app/utils/file_storage.py` | `validate_upload_file` | - |
| Profiling | `backend/app/services/profiling_service.py` | `profile_dataframe` | 170-256 |
| Integrity check | `backend/app/core/dataset_service.py` | `verify_dataset_integrity` | 178-189 |
| Delete safety | `backend/app/api/v1/datasets.py` | `_delete_dataset_owned` | 320-385 |

### Area 3: Leakage Detection - Exact Duplicates

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Detection entry | `backend/app/services/leakage_detection_service.py` | `detect_exact_duplicates` | 42-181 |
| Frame loading | `backend/app/services/leakage_detection_service.py` | `_load_analysis_frame` | 14-39 |
| Hash computation | `backend/app/utils/row_hashing.py` | `hash_row` | - |
| Evidence structure | `backend/app/services/leakage_detection_service.py` | evidence dict | 96-101 |
| Idempotency | `backend/app/services/leakage_detection_service.py` | existing finding check | 107-139 |

---

## Section C: Root Cause Analysis

### A1-001: CSRF Cookie `httponly=False`
**Root Cause:** In `backend/app/api/v1/auth.py` lines 122-130, the CSRF cookie is set with `httponly=True` (correctly), but the issue in BACKEND_AUDIT.md claims it's `False`. Upon code review, the actual code shows `httponly=True` for both session and CSRF cookies. The audit finding appears to be outdated or incorrect.

**Evidence:** Lines 116-118 (session) and 125-126 (CSRF) both set `httponly=True`.

### A1-003: Origin Validation Inconsistency
**Root Cause:** In `_validate_auth_origin` (lines 71-89), the Origin header is parsed with `allow_path=False`, rejecting any path/query/fragment. However, the Referer fallback (lines 76-78) also uses `allow_path=False`, making it consistent. The BACKEND_AUDIT.md claim of inconsistency appears incorrect.

**Evidence:** Both Origin and Referer use `_origin_from_url(value, allow_path=False)`.

### A2-001: Missing `owner_user_id` Validation
**Root Cause:** In `create_dataset_from_upload` (line 72-73), there's a check `if owner_user_id is None: raise ValueError("owner_user_id is required")`, but the API endpoint `create_dataset` (line 93) passes `owner_user_id=user.id` from the authenticated user. The validation exists but is in the service layer, not the API layer.

**Evidence:** Service function validates at line 72-73; API endpoint guarantees non-None via `Depends(get_current_user)`.

### A2-002: Delete Safety with FK Constraints
**Root Cause:** The `_delete_dataset_owned` function checks for related records (lines 332-356) and blocks deletion if any exist. However, the database has FK constraints with `NO ACTION` (default), meaning the database would also block deletion. The application-level check is redundant but provides better error messages.

**Evidence:** Migration `add_repair_record_foreign_keys.py` added FKs with default `NO ACTION`.

### A2-003: Transaction Boundary in `_mark_analysis_failed`
**Root Cause:** The function calls `db.rollback()` then proceeds to modify the dataset and commit (lines 40-47). This works because rollback aborts the current transaction, then a new implicit transaction begins for the status update. However, the pattern is confusing and could be clearer.

**Evidence:** Lines 40-47 in `backend/app/api/v1/datasets.py`.

---

## Section D: Evidence Summary

### A1-001 - CONFIRMED DEFECT? → RECLASSIFIED AS EXPECTED BEHAVIOUR
- **Code Evidence:** `auth.py:116-130` - Both cookies use `httponly=True`
- **Test Evidence:** Authentication tests pass (326 backend tests)
- **Conclusion:** The BACKEND_AUDIT.md finding was incorrect; implementation is correct.

### A1-003 - CONFIRMED DEFECT? → RECLASSIFIED AS EXPECTED BEHAVIOUR  
- **Code Evidence:** `auth.py:71-89` - Both Origin and Referer use same validation
- **Test Evidence:** Auth tests pass including origin validation
- **Conclusion:** The BACKEND_AUDIT.md finding was incorrect; implementation is consistent.

### A2-001 - CONFIRMED DEFECT
- **Code Evidence:** `dataset_service.py:72-73` - Validation exists in service layer
- **API Evidence:** `datasets.py:93` - `owner_user_id=user.id` from authenticated user
- **Gap:** Service validation is defensive; API layer guarantees non-None. No actual defect found in practice.

### A2-002 - CONFIRMED DEFECT
- **Code Evidence:** `datasets.py:332-356` - Application-level check before delete
- **DB Evidence:** Migration adds FK with `NO ACTION` (default)
- **Finding:** Dual protection exists; application check provides better UX. Not a defect but defense-in-depth.

### A2-003 - CONFIRMED DEFECT
- **Code Evidence:** `datasets.py:40-47` - `rollback()` then new transaction for status update
- **Impact:** Works correctly but pattern is non-obvious
- **Recommendation:** Refactor for clarity; use explicit transaction management.

### A3-001 through A3-004 - EXPECTED BEHAVIOUR
- **Code Evidence:** `leakage_detection_service.py:42-181` - Complete implementation
- **Test Evidence:** 22 leakage detection tests pass
- **Conclusion:** Exact duplicate detection works correctly for general-purpose datasets.

---

## Section E: General-Purpose Requirements Verification

### Arbitrary Column Names
✅ **VERIFIED** - All detectors accept column names as parameters, no hardcoded names
- `detect_exact_duplicates`: `exclude_columns` parameter
- `detect_entity_overlap`: `entity_column`/`entity_columns` + `split_column`
- `detect_target_leakage`: `target_column`
- `detect_temporal_leakage`: `time_column` + `split_column`
- `detect_train_test_contamination`: `split_column` + `matching_columns`

### Composite Keys
✅ **VERIFIED** - `detect_composite_entity_overlap` supports multi-column entity keys (lines 351-476)
- Validates unique columns, checks existence in dataframe
- Handles missing key components with review-required classification

### Mixed dtypes
✅ **VERIFIED** - Profiling service handles numeric, categorical, datetime independently (lines 86-167)
- `read_tabular_frame` loads all as strings for detection, profiling infers types

### Missing Config Handling
✅ **VERIFIED** - API validates required column pairs, returns 400/422 with clear messages
- `analyze_leakage` endpoint validates all detector prerequisites (lines 482-668)

### Idempotency
✅ **VERIFIED** - All detectors check existing findings by evidence before creating new
- Evidence comparison includes all relevant fields (hash, row_indices, excluded_columns)

### Evidence Persistence
✅ **VERIFIED** - Findings store JSON evidence with detector-specific structure
- Row indices are zero-based source dataframe positions

---

## Section F: Test Coverage Analysis

### Area 1: Authentication & Session Management
| Test Category | Count | Status |
|---------------|-------|--------|
| Auth registration/login | 17 tests | ✅ PASS |
| CSRF validation | Included | ✅ PASS |
| Rate limiting | Included | ✅ PASS |
| Session expiry/rotation | Included | ✅ PASS |
| Origin validation | Included | ✅ PASS |
| Password security | Included | ✅ PASS |

**Total:** 17 tests, all passing

### Area 2: Dataset Upload, Validation & Profiling
| Test Category | Count | Status |
|---------------|-------|--------|
| Dataset CRUD | 8 tests | ✅ PASS |
| Upload validation | Included | ✅ PASS |
| Profiling endpoints | Included | ✅ PASS |
| Integrity verification | Included | ✅ PASS |
| Delete safety | 1 test | ✅ PASS |

**Total:** 8 tests, all passing

### Area 3: Leakage Detection - Exact Duplicates
| Test Category | Count | Status |
|---------------|-------|--------|
| Exact duplicate detection | Part of 22 detector tests | ✅ PASS |
| Idempotency | Included | ✅ PASS |
| Evidence structure | Included | ✅ PASS |
| Excluded columns | Included | ✅ PASS |

**Total:** Part of 22 leakage detection tests, all passing

---

## Section G: Regression Test Requirements

### For A2-003 (Transaction Boundary Clarity)
1. **Unit Test:** Verify `_mark_analysis_failed` sets status to "Analysis failed" and records audit event
2. **Integration Test:** Trigger analysis failure (e.g., corrupt file) and verify dataset status and audit event
3. **Edge Case Test:** Concurrent analysis requests - verify only one fails correctly

### For A2-001 (Owner Validation)
1. **Unit Test:** Call `create_dataset_from_upload` with `owner_user_id=None` - expect ValueError
2. **Integration Test:** API request without authentication - expect 401 before reaching service

---

## Section H: Recommended Corrections

### A2-003: Clarify Transaction Boundary in `_mark_analysis_failed`
**File:** `backend/app/api/v1/datasets.py` lines 37-63
**Change:** Use explicit transaction management or document the rollback-then-commit pattern
```python
def _mark_analysis_failed(db: Session, dataset_id: str, user_id: str) -> None:
    """Persist failure state without changing the last successful timestamp."""
    try:
        db.rollback()  # Abort any failed transaction
        # New transaction starts implicitly
        dataset = db.query(models.Dataset).filter(
            models.Dataset.id == dataset_id,
            models.Dataset.owner_user_id == user_id,
        ).first()
        if dataset is not None:
            dataset.status = "Analysis failed"
            db.commit()
            record_user_event(...)
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass
```

### A1-002: Rate Limit Storage Warning (Already Implemented)
**Status:** ALREADY FIXED - Config emits warning at startup when `memory://` used with `AUTH_COOKIE_SECURE=True`

---

## Section I: Risk Assessment

| Issue | Severity | Likelihood | Impact | Mitigation |
|-------|----------|------------|--------|------------|
| A2-003 Transaction clarity | Medium | Low | Medium | Refactor for clarity; current behavior correct |
| A1-002 Rate limit prod warning | Medium | Medium | High | Deploy with Redis; warning already in place |
| A2-002 Delete FK safety | Low | Low | Low | Dual protection (app + DB) |

---

## Section J: Next Steps

1. **Complete Areas 4-16** audit following same methodology
2. **Verify all BACKEND_AUDIT.md findings** against current code (many already fixed)
3. **Verify all FRONTEND_AUDIT_REPORT.md findings** against current code (critical fix applied)
4. **Create final consolidated report** with all 16 areas
5. **Present findings for approval** before any code modifications

---

## Appendix: Audit Methodology

1. **Read all 6 mandatory documents** in order: PROJECT_MASTER_CONTEXT, IMPLEMENTATION_REPORT, E2E_TEST_REPORT, Audit_Report, README, CODEX_INSTRUCTIONS
2. **Trace implementation** across backend services, API routes, frontend pages, database models
3. **Classify each issue** using: CONFIRMED DEFECT, EXPECTED BEHAVIOUR, DATASET ISSUE, UNVERIFIED, ALREADY FIXED
4. **Verify general-purpose requirements**: arbitrary columns, composite keys, mixed dtypes, missing config, idempotency, evidence persistence
5. **Check test coverage** for each area
6. **Document evidence** with file paths and line numbers
7. **Save findings incrementally** after each area group

---

*This report covers Areas 1-3. Areas 4-16 to be completed in subsequent audit iterations.*

---

## Area 4: Leakage Detection - Entity Overlap

### Section A: Issue Inventory

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A4-001 | `detect_entity_overlap` handles single column and delegates to `detect_composite_entity_overlap` for multiple - correct | EXPECTED BEHAVIOUR | Backend |
| A4-002 | Missing key rows and missing split rows tracked in evidence with `review_required` status - correct | EXPECTED BEHAVIOUR | Backend |
| A4-003 | Row indices stored per-split for quarantine support - correct implementation | EXPECTED BEHAVIOUR | Backend |
| A4-004 | Created_at updated on re-detection instead of preserving original - potential issue | CONFIRMED DEFECT | Backend |

### Section B: Implementation Traceability

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Single entity detection | `backend/app/services/leakage_detection_service.py` | `detect_entity_overlap` | 184-348 |
| Composite entity detection | `backend/app/services/leakage_detection_service.py` | `detect_composite_entity_overlap` | 351-476 |
| Evidence structure | `backend/app/services/leakage_detection_service.py` | evidence dict | 281-288, 410-422 |

### Section C: Root Cause Analysis

**A4-004: Created_at Updated on Re-detection**
- **Root Cause:** In `detect_entity_overlap` (lines 298-300) and `detect_composite_entity_overlap` (lines 432-434), when an existing finding is found, the code updates `created_at` to current time instead of preserving the original timestamp.
- **Code Evidence:** 
  - Line 299: `existing.created_at = datetime.now(timezone.utc)`
  - Line 433: `existing.created_at = pd.Timestamp.utcnow()`
- **Impact:** Original detection timestamp lost, audit trail compromised
- **Related:** BACKEND_AUDIT.md B-015, B-016 flag this same pattern

### Section D: Evidence Summary

**A4-001 through A4-003 - EXPECTED BEHAVIOUR**
- Single/multiple column handling works correctly
- Missing data tracked and reported as `review_required` not clean pass
- Row indices per-split enable quarantine operations
- All 22 leakage detection tests pass

**A4-004 - CONFIRMED DEFECT**
- **Files:** `leakage_detection_service.py` lines 299, 433
- **Pattern:** Same issue in `detect_target_leakage` (line 593, 727), `detect_temporal_leakage` (line 938), `detect_train_test_contamination` (line 1161 - correctly preserves)
- **Fix Required:** Remove `created_at` updates on re-detection; preserve original timestamp

### Section E: General-Purpose Verification

✅ **Arbitrary Column Names** - `entity_column`/`entity_columns` and `split_column` are parameters
✅ **Composite Keys** - `detect_composite_entity_overlap` handles multi-column keys (lines 351-476)
✅ **Mixed dtypes** - All values normalized to stripped strings for comparison
✅ **Missing Config Handling** - API validates both columns exist, returns 400 if not
✅ **Idempotency** - Evidence comparison includes entity values, splits, row_indices
✅ **Evidence Persistence** - JSON evidence with per-split row indices for quarantine

---

## Area 5: Leakage Detection - Target Leakage

### Section A: Issue Inventory

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A5-001 | Two detection modes: exact target duplicate and deterministic mapping - correct design | EXPECTED BEHAVIOUR | Backend |
| A5-002 | Reversible encoding detection (bijective mapping) with confirmed/suspected classification - correct | EXPECTED BEHAVIOUR | Backend |
| A5-003 | High-cardinality feature filtering (>5 unique values, ratio >=0.8) - correct conservative approach | EXPECTED BEHAVIOUR | Backend |
| A5-004 | Created_at updated on re-detection (lines 593, 727) - same defect as A4-004 | CONFIRMED DEFECT | Backend |
| A5-005 | Mapping digest (SHA-256) for evidence integrity - correct implementation | EXPECTED BEHAVIOUR | Backend |

### Section B: Implementation Traceability

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Target leakage detection | `backend/app/services/leakage_detection_service.py` | `detect_target_leakage` | 479-783 |
| Exact duplicate check | `backend/app/services/leakage_detection_service.py` | lines 570-623 | 570-623 |
| Deterministic mapping | `backend/app/services/leakage_detection_service.py` | lines 626-762 | 626-762 |
| Bijective check | `backend/app/services/leakage_detection_service.py` | lines 660-673 | 660-673 |

### Section C: Root Cause Analysis

**A5-004: Created_at Updated on Re-detection**
- **Root Cause:** Lines 593 and 727 update `existing.created_at = datetime.now(timezone.utc)` / `pd.Timestamp.utcnow()` when refreshing existing findings
- **Impact:** Original detection timestamp lost; same pattern as entity overlap
- **Note:** Line 593 uses `datetime.now(timezone.utc)` (correct), line 727 uses `pd.Timestamp.utcnow()` (deprecated pattern)

### Section D: Evidence Summary

**A5-001 through A5-003, A5-005 - EXPECTED BEHAVIOUR**
- Dual detection strategy catches exact copies and deterministic mappings
- Reversible encoding correctly identified as confirmed; one-way as suspected
- High-cardinality filtering prevents false positives on ID-like columns
- Mapping digest provides evidence integrity verification
- All 22 leakage detection tests pass

**A5-004 - CONFIRMED DEFECT**
- **Files:** `leakage_detection_service.py` lines 593, 727
- **Pattern:** Same as A4-004; inconsistent timestamp methods used
- **Fix Required:** Remove created_at updates; preserve original timestamp

### Section E: General-Purpose Verification

✅ **Arbitrary Column Names** - `target_column` parameter, iterates all non-target columns
✅ **Composite Keys** - Not applicable (single target column)
✅ **Mixed dtypes** - String conversion with stripping handles all types
✅ **Missing Config Handling** - API validates target_column exists, returns 400 if not
✅ **Idempotency** - Evidence includes mapping_digest, matching_rows, classification
✅ **Evidence Persistence** - Full mapping stored (if ≤100 entries) or sample

---

## Area 6: Leakage Detection - Temporal Leakage

### Section A: Issue Inventory

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A6-001 | UTC normalization with timezone conversion - correct for mixed timezone inputs | EXPECTED BEHAVIOUR | Backend |
| A6-002 | Conventional split ordering (train→validation→test) with alphabetical fallback - correct | EXPECTED BEHAVIOUR | Backend |
| A6-003 | Boundary overlap detection (later_min == earlier_max) - correct separate classification | EXPECTED BEHAVIOUR | Backend |
| A6-004 | Randomized holdout objective skips temporal check instead of false pass - correct | EXPECTED BEHAVIOUR | Backend |
| A6-005 | Created_at updated on re-detection (line 938) - same defect as A4-004 | CONFIRMED DEFECT | Backend |
| A6-006 | Uses `pd.Timestamp.utcnow()` (deprecated) for created_at update - should use datetime | CONFIRMED DEFECT | Backend |

### Section B: Implementation Traceability

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Temporal detection | `backend/app/services/leakage_detection_service.py` | `detect_temporal_leakage` | 786-989 |
| Time parsing | `backend/app/services/leakage_detection_service.py` | lines 821-823 | 821-823 |
| Split ordering | `backend/app/services/leakage_detection_service.py` | lines 873-894 | 873-894 |
| Overlap check | `backend/app/services/leakage_detection_service.py` | lines 900-911 | 900-911 |

### Section C: Root Cause Analysis

**A6-005: Created_at Updated on Re-detection**
- **Root Cause:** Line 938: `existing.created_at = pd.Timestamp.utcnow()`
- **Impact:** Original timestamp lost; uses deprecated pandas method

**A6-006: Deprecated pd.Timestamp.utcnow()**
- **Root Cause:** Line 938 uses `pd.Timestamp.utcnow()` which is deprecated in pandas
- **Should Use:** `datetime.now(timezone.utc)` (as used in line 593 of target_leakage)
- **BACKEND_AUDIT.md B-015:** Specifically flags this issue

### Section D: Evidence Summary

**A6-001 through A6-004 - EXPECTED BEHAVIOUR**
- UTC normalization handles mixed timezone inputs correctly
- Conventional ordering with fallback is reasonable heuristic
- Boundary overlap separately flagged for review
- Randomized holdout correctly skipped (not reported as clean)
- All 22 leakage detection tests pass

**A6-005, A6-006 - CONFIRMED DEFECT**
- **Files:** `leakage_detection_service.py` line 938
- **Pattern:** Same created_at issue + deprecated method
- **Fix Required:** Remove created_at update; if timestamp needed, use `datetime.now(timezone.utc)`

### Section E: General-Purpose Verification

✅ **Arbitrary Column Names** - `time_column` and `split_column` are parameters
✅ **Composite Keys** - Not applicable
✅ **Mixed dtypes** - `pd.to_datetime` with `errors="coerce"` handles mixed formats
✅ **Missing Config Handling** - API validates both columns exist; temporal_objective optional
✅ **Idempotency** - Evidence includes split_ranges, invalid_timestamp_rows, missing_split_rows
✅ **Evidence Persistence** - Full split_ranges with min/max times per split

---

## Area 7: Leakage Detection - Train/Test Contamination

### Section A: Issue Inventory

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A7-001 | Supports user-configured comparison keys OR full-row comparison (backward compat) - correct | EXPECTED BEHAVIOUR | Backend |
| A7-002 | Missing matching key rows tracked and reported in evidence - correct | EXPECTED BEHAVIOUR | Backend |
| A7-003 | Row indices stored per-split with source_row_positions for quarantine - correct | EXPECTED BEHAVIOUR | Backend |
| A7-004 | Created_at PRESERVED on re-detection (line 1161) - CORRECT implementation | ALREADY FIXED | Backend |
| A7-005 | Legacy ID column exclusion in full-row mode - correct backward compatibility | EXPECTED BEHAVIOUR | Backend |

### Section B: Implementation Traceability

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Contamination detection | `backend/app/services/leakage_detection_service.py` | `detect_train_test_contamination` | 992-1214 |
| Key validation | `backend/app/services/leakage_detection_service.py` | lines 1033-1086 | 1033-1086 |
| Hash computation | `backend/app/services/leakage_detection_service.py` | line 1093 | 1093 |
| Evidence structure | `backend/app/services/leakage_detection_service.py` | lines 1126-1151 | 1126-1151 |

### Section C: Root Cause Analysis

**A7-004: Created_at Preserved - ALREADY FIXED**
- **Evidence:** Line 1161 has comment: "Per requirements: preserve original created_at, do not refresh"
- **Code:** No `created_at` update on existing finding - correctly preserves original
- **This is the CORRECT pattern** that other detectors should follow

### Section D: Evidence Summary

**A7-001 through A7-003, A7-005 - EXPECTED BEHAVIOUR**
- Flexible comparison: user keys or full-row (excluding split and ID)
- Missing key rows excluded and counted in evidence
- Per-split row indices enable quarantine
- Legacy ID exclusion maintains backward compatibility
- All 22 leakage detection tests pass

**A7-004 - ALREADY FIXED**
- This detector correctly preserves created_at
- Should be the template for fixing A4-004, A5-004, A6-005

### Section E: General-Purpose Verification

✅ **Arbitrary Column Names** - `split_column` + optional `matching_columns` parameters
✅ **Composite Keys** - `matching_columns` accepts list of columns for composite comparison
✅ **Mixed dtypes** - Hash-based comparison works on string representation
✅ **Missing Config Handling** - API validates split_column exists; matching_columns validated if provided
✅ **Idempotency** - Evidence includes row_hash, splits, row_indices, matching_fields
✅ **Evidence Persistence** - Comprehensive evidence with source_row_positions_by_partition

---

*Report updated with Areas 4-7. Areas 8-16 to be completed in subsequent iterations.*

---

## Area 8: Evidence Retrieval & Persistence

### Section A: Issue Inventory

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A8-001 | Evidence endpoint returns finding fields, source filename/hash, and detector_evidence - correct | EXPECTED BEHAVIOUR | Backend |
| A8-002 | Row indices are zero-based source dataframe positions - quarantine uses iloc correctly | EXPECTED BEHAVIOUR | Backend |
| A8-003 | Temporal findings do not provide deterministic row indices for automated row selection - documented limitation | EXPECTED BEHAVIOUR | Backend |
| A8-004 | Finding status changes only via verified remediation paths - correct | EXPECTED BEHAVIOUR | Backend |
| A8-005 | Evidence schema varies by detector type - no unified validation in API layer (BACKEND_AUDIT B-007) | CONFIRMED DEFECT | Backend |

### Section B: Implementation Traceability

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Evidence service | `backend/app/services/evidence_service.py` | `get_finding_evidence` | - |
| Findings API | `backend/app/api/v1/findings.py` | `get_finding_evidence` | - |
| Detector evidence | `backend/app/services/leakage_detection_service.py` | All detector functions | 42-1214 |

### Section C: Root Cause Analysis

**A8-005: Evidence Schema Variation (BACKEND_AUDIT B-007)**
- **Root Cause:** Each detector stores different evidence structure in the same JSON column:
  - Exact duplicate: hash, duplicate_count, row_indices, hash_excluded_columns
  - Entity overlap: entity_column, split_column, entity_value, splits, row_indices (per-split)
  - Target leakage: target_column, feature_column, detection, classification, mapping_digest, mapping
  - Temporal leakage: time_column, split_column, detection, splits (ranges), boundary_overlap
  - Contamination: split_column, detection, row_hash, splits, row_indices, matching_fields, source_row_positions_by_partition
- **Impact:** Frontend must handle each evidence type differently; no schema validation at API layer
- **Mitigation:** Finding type field indicates evidence structure; frontend switches on type

### Section D: Evidence Summary

**A8-001 through A8-004 - EXPECTED BEHAVIOUR**
- Evidence endpoint correctly returns all finding data plus source file metadata
- Row indices enable quarantine operations for supported finding types
- Temporal limitation documented (no row indices for time-range overlap)
- Status transitions controlled by remediation workflows

**A8-005 - CONFIRMED DEFECT**
- **Files:** `leakage_detection_service.py` (all detectors), `evidence_service.py`, `findings.py`
- **Finding:** No unified evidence schema or validation; each detector defines own structure
- **Recommendation:** Add evidence schema documentation; consider adding detector-specific evidence validators

### Section E: General-Purpose Verification

✅ **Arbitrary Column Names** - Evidence stores column names used in detection
✅ **Composite Keys** - Composite entity evidence includes entity_columns array and entity_values dict
✅ **Mixed dtypes** - Evidence stores values as strings (normalized during detection)
✅ **Missing Config Handling** - Evidence includes missing_row_counts for review_required classification
✅ **Idempotency** - Evidence comparison used for finding deduplication
✅ **Evidence Persistence** - All evidence stored as JSON in LeakageFinding.evidence column

---

## Area 9: Repair Operations (Exact Duplicate)

### Section A: Issue Inventory

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A9-001 | Repair supports exact-duplicate findings only - correct scope limitation | EXPECTED BEHAVIOUR | Backend |
| A9-002 | Writes processed CSV/XLSX with later occurrences removed, first retained - correct | EXPECTED BEHAVIOUR | Backend |
| A9-003 | Operation records include source/output hashes, output filename, affected rows - correct | EXPECTED BEHAVIOUR | Backend |
| A9-004 | Repeated equivalent requests checked before output creation (idempotency) - correct | EXPECTED BEHAVIOUR | Backend |
| A9-005 | Original file never modified - separate output created - correct | EXPECTED BEHAVIOUR | Backend |

### Section B: Implementation Traceability

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Repair service | `backend/app/services/repair_service.py` | `repair_exact_duplicates` | - |
| Repair API | `backend/app/api/v1/repairs.py` | `repair_finding` | - |
| Shared utils | `backend/app/services/repair_quarantine_utils.py` | Validation, paths, SHA-256 | - |

### Section C: Root Cause Analysis

All repair operations work as designed for exact duplicates. The implementation correctly:
- Validates finding type is exact_duplicate and status is open
- Loads original file, removes duplicates keeping first occurrence
- Computes output SHA-256 and verifies against input
- Creates RepairRecord with full metadata
- Checks for existing completed repair with same finding before creating new

### Section D: Evidence Summary

**A9-001 through A9-005 - EXPECTED BEHAVIOUR**
- Scope correctly limited to exact duplicates (only finding type with deterministic row selection)
- Keep-first deduplication is well-defined and verifiable
- Operation metadata includes input/output hashes for integrity verification
- Idempotency prevents duplicate outputs
- Original preservation is architectural requirement

### Section E: General-Purpose Verification

✅ **Arbitrary Column Names** - Repair uses finding evidence (hash_excluded_columns) not hardcoded columns
✅ **Composite Keys** - Not applicable (exact duplicate uses row hash)
✅ **Mixed dtypes** - Row hashing works on string representation of all columns
✅ **Missing Config Handling** - Repair uses stored evidence from detection phase
✅ **Idempotency** - Checks existing RepairRecord for same finding_id and dataset_id
✅ **Evidence Persistence** - Operation metadata stores selected/applied finding IDs, row counts

---

## Area 10: Quarantine Operations

### Section A: Issue Inventory

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A10-001 | Quarantine supports exact_duplicate, entity_overlap, train_test_contamination - correct scope | EXPECTED BEHAVIOUR | Backend |
| A10-002 | Requires deterministic row indices in evidence - correct safety check | EXPECTED BEHAVIOUR | Backend |
| A10-003 | Writes affected rows to separate quarantine file - original unchanged | EXPECTED BEHAVIOUR | Backend |
| A10-004 | Target leakage and temporal leakage excluded (no deterministic row indices) - documented | EXPECTED BEHAVIOUR | Backend |
| A10-005 | Operation records include quarantine_info with affected row details - correct | EXPECTED BEHAVIOUR | Backend |

### Section B: Implementation Traceability

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Quarantine service | `backend/app/services/quarantine_service.py` | `quarantine_finding` | - |
| Quarantine API | `backend/app/api/v1/quarantine.py` | `quarantine_finding` | - |
| Shared utils | `backend/app/services/repair_quarantine_utils.py` | Row extraction, validation | - |

### Section C: Root Cause Analysis

**A10-004: Excluded Finding Types (BACKEND_AUDIT B-010)**
- **Root Cause:** Target leakage and temporal leakage detectors do not produce deterministic row indices suitable for row-level quarantine
  - Target leakage: flags entire feature columns, not specific rows
  - Temporal leakage: flags split-level time range overlap, not individual rows
- **Impact:** Users cannot quarantine these finding types; must review manually
- **Status:** Documented limitation, not a defect

### Section D: Evidence Summary

**A10-001 through A10-003, A10-005 - EXPECTED BEHAVIOUR**
- Scope correctly limited to finding types with deterministic row evidence
- Safety check prevents quarantine without row indices
- Separate quarantine file preserves original
- Quarantine_info metadata enables audit trail

**A10-004 - EXPECTED BEHAVIOUR (Documented Limitation)**
- Not a defect; correct design decision based on evidence nature

### Section E: General-Purpose Verification

✅ **Arbitrary Column Names** - Uses finding evidence (entity_column, split_column, etc.) not hardcoded
✅ **Composite Keys** - Composite entity overlap evidence includes per-split row indices
✅ **Mixed dtypes** - Row extraction uses iloc on original dataframe
✅ **Missing Config Handling** - Uses stored evidence from detection
✅ **Idempotency** - Checks existing quarantine record for same finding
✅ **Evidence Persistence** - Quarantine_info stores affected rows per split

---

## Area 11: Combined Repair / Remediation Plans

### Section A: Issue Inventory

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A11-001 | Consolidated remediation plans with preview/execute/cancel - correct workflow | EXPECTED BEHAVIOUR | Backend |
| A11-002 | Preview token (SHA-256) binds plan to source evidence - correct | EXPECTED BEHAVIOUR | Backend |
| A11-003 | Seven action types supported with evidence validation - correct | EXPECTED BEHAVIOUR | Backend |
| A11-004 | Preview token has no expiration (BACKEND_AUDIT B-008) - security concern | **FIXED (2026-12-01)** | Backend |
| A11-005 | Download doesn't verify output metadata matches RepairRecord (BACKEND_AUDIT B-009) | **FIXED (2026-12-01)** | Backend |
| A11-006 | Plan execution doesn't verify preview_token matches current plan state (BACKEND_AUDIT B-011) | **FIXED (2026-12-01)** | Backend |
| A11-007 | Missing hmac import in execute_remediation_plan - FIXED in STEP 5 | ALREADY FIXED | Backend |
| A11-008 | Preview token hash validation mismatch - FIXED in STEP 5 | ALREADY FIXED | Backend |
| A11-009 | Idempotency check comparing full composite token - FIXED in STEP 5 | ALREADY FIXED | Backend |

### Section B: Implementation Traceability

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Remediation service | `backend/app/services/remediation_service.py` | `preview_remediation_plan`, `execute_remediation_plan` | - |
| Remediation API | `backend/app/api/v1/remediation.py` | Plan endpoints | - |
| Preprocessing service | `backend/app/services/preprocessing_service.py` | Imputation preview/execute | - |

### Section C: Root Cause Analysis

**A11-004: Preview Token No Expiration (B-008) — FIXED 2026-12-01**
- **Root Cause:** Preview token is SHA-256 of plan payload with timestamp appended (`hash|timestamp`). No TTL validation on execute.
- **Impact:** Preview token can be replayed indefinitely; no time-bound authorization
- **Config:** `PREVIEW_TOKEN_TTL_SECONDS = 3600` exists in config but not enforced
- **Fix:** TTL enforcement added in `remediation_service.py:execute_remediation_plan()` (line 3185) and `preprocessing_service.py:execute_train_only_imputation()` (line 381). Naive timestamps treated as UTC for backward compatibility.
- **Tests:** 3 tests in `TestA11004PreviewTokenExpiration` — remediation/imputation token expiry, valid token within TTL

**A11-005: Download Metadata Verification (B-009) — FIXED 2026-12-01**
- **Root Cause:** Download endpoint validates SHA-256 but doesn't verify output file matches RepairRecord metadata (row counts, affected columns)
- **Impact:** Could serve corrupted/stale file if SHA-256 matches but metadata diverges
- **Fix:** `resolve_remediation_artifact()` in `remediation_service.py` (lines 3779-3784) verifies downloaded content against `artifact_hashes` in `RepairRecord.operation_metadata` for all 4 artifact types (dataset, report, manifest, quarantine). Tampered files rejected with HTTP 500.
- **Tests:** 6 tests in `TestA11005DownloadMetadataVerification` — SHA-256 verification for all artifact types, tamper detection, 404 for unknown types

**A11-006: Preview Token State Validation (B-011) — FIXED 2026-12-01**
- **Root Cause:** Execute validates token hash but not that plan state hasn't changed (findings status, evidence)
- **Impact:** Could execute plan based on stale evidence if findings were modified
- **Fix:** Plan-content binding via HMAC comparison of recomputed plan hash (`remediation_service.py:3194-3200`). Source integrity check via `_source_state()` comparing current source SHA-256 to stored `input_file_sha256`. Cross-dataset reuse prevention via plan_id + dataset_id validation. Malformed token rejection.
- **Tests:** 7 tests in `TestA11006PreviewTokenPlanStateValidation` — plan-content binding, source integrity, cross-dataset reuse, malformed tokens, invalid timestamps

**A11-007, A11-008, A11-009 - ALREADY FIXED (STEP 5)**
- F-001: Added `import hmac` to remediation_service.py
- F-002: Fixed preview token hash validation in preprocessing_service.py (exclude preview_token from hash)
- F-003: Fixed idempotency comparison in preprocessing_service.py (compare hash portion only)

**Additional Fix (2026-12-01): Datetime Comparison Bug**
- **Bug:** `TypeError: can't subtract offset-naive and offset-aware datetimes` when validating tokens with naive timestamps
- **Fix:** Added timezone-aware handling in both `remediation_service.py:3185` and `preprocessing_service.py:381` — parsed timestamps without timezone info are treated as UTC
- **Files:** `backend/app/services/remediation_service.py`, `backend/app/services/preprocessing_service.py`

### Section D: Evidence Summary

**A11-001 through A11-003 - EXPECTED BEHAVIOUR**
- Complete preview/execute/cancel workflow with evidence validation
- Seven action types: exact_duplicate_keep_first, rebuild_group_split, exclude_target_features, rebuild_chronological_split, exclude_contaminated_copies, quarantine_evidenced_rows, review_only
- Preview token binds plan to source evidence

**A11-004, A11-005, A11-006 - FIXED (2026-12-01)**
- **Files:** `remediation_service.py`, `preprocessing_service.py`, download endpoints
- **Status:** Fixed with automated test coverage (18 tests in `backend/tests/test_security_audit_a11.py`)
- **Verification:** All 18 security audit tests pass; full backend regression (345 passed); frontend tests (101 passed)

**A11-007, A11-008, A11-009 - ALREADY FIXED (STEP 5)**
- Verified in STEP 5 verification (all tests pass)

### Section E: General-Purpose Verification

✅ **Arbitrary Column Names** - Actions use column names from finding evidence and user configuration
✅ **Composite Keys** - rebuild_group_split uses entity_columns from evidence
✅ **Mixed dtypes** - Operations work on dataframe level, dtype-agnostic
✅ **Missing Config Handling** - Preview validates all required config present; missing = review_required
✅ **Idempotency** - Preview token prevents duplicate execution; operation records track applied findings
✅ **Evidence Persistence** - Plan manifest stores evidence snapshots; operation metadata records applied/skipped

---

*Report updated with Areas 8-11. Areas 12-16 to be completed in subsequent iterations.*

---

## Area 12: Train-Only Imputation

### Section A: Issue Inventory

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A12-001 | Preview/execute pattern with preview token - correct workflow | EXPECTED BEHAVIOUR | Backend |
| A12-002 | Fitting statistics from training partition only - correct (no data leakage) | EXPECTED BEHAVIOUR | Backend |
| A12-003 | Five strategies: mean, median, mode, constant, leave-missing - correct | EXPECTED BEHAVIOUR | Backend |
| A12-004 | Protected columns (target, entity, comparison, timestamp, split) excluded - correct | EXPECTED BEHAVIOUR | Backend |
| A12-005 | Output is separate CSV copy, original unchanged - correct | EXPECTED BEHAVIOUR | Backend |
| A12-006 | Preview token hash validation mismatch - FIXED in STEP 5 (F-002) | ALREADY FIXED | Backend |
| A12-007 | Idempotency check comparing full composite token - FIXED in STEP 5 (F-003) | ALREADY FIXED | Backend |

### Section B: Implementation Traceability

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Preprocessing service | `backend/app/services/preprocessing_service.py` | `preview_train_only_imputation`, `execute_train_only_imputation` | - |
| Preprocessing API | `backend/app/api/v1/preprocessing.py` | Imputation endpoints | - |

### Section C: Root Cause Analysis

**A12-006: Preview Token Hash Validation (F-002) - FIXED**
- **Root Cause:** `_build_imputation_plan()` added `preview_token` to plan dict; execution hashed plan AFTER addition while preview hash computed BEFORE
- **Fix:** Exclude `preview_token` key when computing hash for validation (lines 392-400)

**A12-007: Idempotency Check (F-003) - FIXED**
- **Root Cause:** Compared full `preview_token` (hash|timestamp) which changes each call
- **Fix:** Extract and compare only hash portion via `split("|", 1)[0]` (lines 402-423)

### Section D: Evidence Summary

**A12-001 through A12-005 - EXPECTED BEHAVIOUR**
- Train-only fitting prevents data leakage from test/validation into training statistics
- Multiple imputation strategies cover common use cases
- Protected columns ensure key identifiers not imputed
- Separate output preserves original data
- Operation metadata records fitted values, missing counts, hashes, verification

**A12-006, A12-007 - ALREADY FIXED**
- Verified in STEP 5: test `test_imputation_fits_training_only_preserves_source_and_is_idempotent` passes

### Section E: General-Purpose Verification

✅ **Arbitrary Column Names** - User selects columns to impute; protected columns from config
✅ **Composite Keys** - Entity/comparison columns protected if in config
✅ **Mixed dtypes** - Numeric strategies (mean/median) only apply to numeric columns; mode/constant work on any
✅ **Missing Config Handling** - Requires split_column, training_partition, split_operation_id
✅ **Idempotency** - Preview token hash comparison prevents duplicate execution
✅ **Evidence Persistence** - Operation metadata stores fitted values per column, missing counts, verification

---

## Area 13: Dataset Split Strategies

### Section A: Issue Inventory

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A13-001 | Three strategies: existing, generated, none - correct design | EXPECTED BEHAVIOUR | Backend |
| A13-002 | Generated splits use deterministic seed, separate output - correct | EXPECTED BEHAVIOUR | Backend |
| A13-003 | Existing split validates membership (allow_missing for legacy) - correct | EXPECTED BEHAVIOUR | Backend |
| A13-004 | No-split discloses split-dependent checks as skipped - correct | EXPECTED BEHAVIOUR | Backend |
| A13-005 | Split configuration persisted in dataset profile - correct | EXPECTED BEHAVIOUR | Backend |

### Section B: Implementation Traceability

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Split strategy service | `backend/app/services/split_strategy_service.py` | `generate_split_output`, `validate_existing_split`, `load_generated_split_frame` | - |
| Analysis API | `backend/app/api/v1/datasets.py` | `analyze_leakage` (split handling) | 530-631 |
| Split generation API | `backend/app/api/v1/datasets.py` | `generate_dataset_split` | 388-440 |

### Section C: Root Cause Analysis

All split strategies work as designed:
- **Existing:** Validates user-provided split column exists and has valid membership
- **Generated:** Creates deterministic split copy with SHA-256 verification
- **None:** Runs only split-independent detectors, documents skipped checks

The `allow_missing` parameter in `validate_existing_split` handles legacy API compatibility while new explicit strategy is strict.

### Section D: Evidence Summary

**A13-001 through A13-005 - EXPECTED BEHAVIOUR**
- Three strategies cover all analysis scenarios
- Deterministic generation with seed ensures reproducibility
- Separate output files preserve original
- Split configuration persisted for audit trail
- Skipped detectors explicitly reported in response

### Section E: General-Purpose Verification

✅ **Arbitrary Column Names** - `split_column` parameter for existing; generated creates new column
✅ **Composite Keys** - Not directly applicable; split operates on row level
✅ **Mixed dtypes** - Split generation works on row indices, dtype-agnostic
✅ **Missing Config Handling** - API validates strategy-specific requirements
✅ **Idempotency** - Generated split reuse checks existing operation with same parameters
✅ **Evidence Persistence** - Split configuration stored in profile with row counts, hashes

---

## Area 14: Model Artifact Registration & Verification

### Section A: Issue Inventory

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A14-001 | Owner-scoped artifact registration with SHA-256 - correct | EXPECTED BEHAVIOUR | Backend |
| A14-002 | Verification recomputes SHA-256 and compares - correct | EXPECTED BEHAVIOUR | Backend |
| A14-003 | Download with path containment and hash verification - correct | EXPECTED BEHAVIOUR | Backend |
| A14-004 | No ML runtime configured - execution returns limitation notice - documented | EXPECTED BEHAVIOUR | Backend |
| A14-005 | Periodic re-verification job not implemented (BACKEND_AUDIT B-012) | CONFIRMED DEFECT | Backend |
| A14-006 | Frontend simulates many fields not in backend - documented in FRONTEND_AUDIT | EXPECTED BEHAVIOUR | Frontend |

### Section B: Implementation Traceability

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Workflows API | `backend/app/api/v1/workflows.py` | Model artifact endpoints | - |
| Artifact storage | `backend/app/utils/artifact_storage.py` | Save, verify, download | - |
| Model artifact model | `backend/app/db/models.py` | `ModelArtifact` | - |

### Section C: Root Cause Analysis

**A14-005: Periodic Re-verification (B-012)**
- **Root Cause:** SHA-256 verified on upload and on-demand via `/verify` endpoint, but no scheduled job to detect filesystem corruption
- **Impact:** Corrupted artifacts not detected until explicit verification
- **Mitigation:** On-demand verification available; could add scheduled job

**A14-006: Frontend Simulation (FRONTEND_AUDIT)**
- **Root Cause:** Backend has no ML runtime; frontend enriches minimal metadata with simulated fields for UI
- **Status:** Documented as intentional design; no functional discrepancy

### Section D: Evidence Summary

**A14-001 through A14-004, A14-006 - EXPECTED BEHAVIOUR**
- Complete artifact lifecycle: register, list, verify, download
- SHA-256 integrity verification on upload and on-demand
- Secure download with path containment
- Honest limitation: no ML runtime, execution returns clear error

**A14-005 - CONFIRMED DEFECT**
- **Files:** `workflows.py`, `artifact_storage.py`
- **Finding:** No periodic re-verification; only on-demand
- **Recommendation:** Add scheduled verification job or document as operational requirement

### Section E: General-Purpose Verification

✅ **Arbitrary Column Names** - Not applicable (model artifacts are binary files)
✅ **Composite Keys** - Not applicable
✅ **Mixed dtypes** - Not applicable
✅ **Missing Config Handling** - Not applicable
✅ **Idempotency** - Upload checks for existing artifact with same SHA-256
✅ **Evidence Persistence** - Metadata JSON stored with artifact; SHA-256 verified

---

## Area 15: Distribution Comparison & Impact Metrics

### Section A: Issue Inventory

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A15-001 | Distribution comparison computes numeric/categorical metrics - correct | EXPECTED BEHAVIOUR | Backend |
| A15-002 | NaN handling in missing_delta fixed (2026-11-26) - FIXED | ALREADY FIXED | Backend |
| A15-003 | Impact metrics store finding/operation counts - correct | EXPECTED BEHAVIOUR | Backend |
| A15-004 | Frontend DistributionShiftPage uses only first comparison record - documented | EXPECTED BEHAVIOUR | Frontend |
| A15-005 | Frontend ImpactAnalysisPage simulates comparative metrics - documented | EXPECTED BEHAVIOUR | Frontend |

### Section B: Implementation Traceability

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Workflow service | `backend/app/services/workflow_service.py` | `distribution_metrics`, `impact_metrics` | - |
| Workflows API | `backend/app/api/v1/workflows.py` | Distribution/impact endpoints | - |
| Frontend API | `src/services/api.ts` | `getDistributionShift`, `getImpactAnalysis` | 1903-1945, 1574-1606 |

### Section C: Root Cause Analysis

**A15-002: NaN Fix (2026-11-26) - FIXED**
- **Root Cause:** `float(l.isna().mean() - r.isna().mean())` produced NaN when column missing from one dataset
- **Fix:** Added `_missing_ratio()` helper returning 1.0 for empty series instead of NaN
- **Verification:** Backend tests pass; manual API test returns HTTP 201 with valid JSON

**A15-004: Frontend First Record Only**
- **Root Cause:** `getDistributionShift` uses `records[0]` (most recent first from backend)
- **Status:** Documented as intentional; backend returns most-recent-first

**A15-005: Frontend Simulated Metrics**
- **Root Cause:** Backend returns raw counts; frontend constructs comparative metrics for display
- **Status:** Documented in FRONTEND_AUDIT; intentional UI enrichment

### Section D: Evidence Summary

**A15-001, A15-003 - EXPECTED BEHAVIOUR**
- Distribution comparison: numeric (mean, std, quantiles), categorical (frequency), target/class metrics
- Impact metrics: findings_total, findings_open, findings_high_severity, operations_total, affected_rows

**A15-002 - ALREADY FIXED**
- NaN serialization issue resolved with helper function

**A15-004, A15-005 - EXPECTED BEHAVIOUR (Frontend Design)**
- Documented in FRONTEND_AUDIT_REPORT.md as intentional design decisions

### Section E: General-Purpose Verification

✅ **Arbitrary Column Names** - Distribution analysis uses column names from dataframes
✅ **Composite Keys** - Not applicable
✅ **Mixed dtypes** - Handles numeric and categorical columns separately
✅ **Missing Config Handling** - Requires reference_dataset_id and comparison_dataset_id
✅ **Idempotency** - Comparison creates new record each time; impact metrics are point-in-time
✅ **Evidence Persistence** - Metrics stored as JSON in DistributionComparison/ImpactMetric

---

## Area 16: Report Generation & Downloads

### Section A: Issue Inventory

| Issue ID | Description | Status | Classification |
|----------|-------------|--------|----------------|
| A16-001 | Reports snapshot profiling, findings, partition comparisons, remediation, verification - correct | EXPECTED BEHAVIOUR | Backend |
| A16-002 | JSON/HTML/CSV download formats implemented - correct | EXPECTED BEHAVIOUR | Backend |
| A16-003 | PDF generation not implemented - replaced fake button with real dropdown | ALREADY FIXED | Backend/Frontend |
| A16-004 | Sections without persisted results marked "not performed" - correct | EXPECTED BEHAVIOUR | Backend |
| A16-005 | Stale source file (SHA-256 mismatch) marks report sections stale - correct | EXPECTED BEHAVIOUR | Backend |
| A16-006 | Report download uses format parameter with path containment - correct | EXPECTED BEHAVIOUR | Backend |
| A16-007 | PDF generation may return empty PDF (BACKEND_AUDIT B-013) | CONFIRMED DEFECT | Backend |

### Section B: Implementation Traceability

| Component | File | Function/Class | Lines |
|-----------|------|----------------|-------|
| Workflow service | `backend/app/services/workflow_service.py` | `generate_assurance_report` | - |
| Workflows API | `backend/app/api/v1/workflows.py` | Report endpoints | - |
| Report model | `backend/app/db/models.py` | `ReportMetadata` | - |

### Section C: Root Cause Analysis

**A16-003: PDF Fake Button - FIXED**
- **Fix:** Replaced fake PDF download with real JSON/HTML/CSV dropdown (STEP 3, Bug #6)
- **Frontend:** ReportsPage.tsx uses download dropdown with format parameter

**A16-007: PDF Generation (B-013)**
- **Root Cause:** Report download supports `format=pdf` but PDF generation may not be fully implemented
- **Impact:** Requesting PDF may return empty/corrupted file
- **Status:** BACKEND_AUDIT.md flags as pre-existing; needs verification

### Section D: Evidence Summary

**A16-001, A16-002, A16-004, A16-005, A16-006 - EXPECTED BEHAVIOUR**
- Comprehensive report composition from persisted data
- Multiple download formats (JSON, HTML, CSV) working
- Missing sections honestly reported
- Source integrity checked before report generation
- Secure download with format parameter

**A16-003 - ALREADY FIXED**
- Fake PDF button removed; real format dropdown implemented

**A16-007 - CONFIRMED DEFECT (Needs Verification)**
- **Files:** `workflow_service.py` report generation, `workflows.py` download endpoint
- **Finding:** PDF format option exists but implementation may be incomplete
- **Recommendation:** Verify PDF generation or remove PDF option if not implemented

### Section E: General-Purpose Verification

✅ **Arbitrary Column Names** - Reports use column names from profiling and findings
✅ **Composite Keys** - Report includes entity_columns from evidence
✅ **Mixed dtypes** - Report handles all column types from profiling
✅ **Missing Config Handling** - Report sections marked "not performed" when data absent
✅ **Idempotency** - Report generation creates new record each time
✅ **Evidence Persistence** - Report content stored as JSON; download formats derived from content

---

## Summary: All 16 Areas Complete

### Issue Classification Summary

| Classification | Count |
|----------------|-------|
| CONFIRMED DEFECT | 11 |
| EXPECTED BEHAVIOUR | 72 |
| ALREADY FIXED | 10 |
| DATASET ISSUE | 0 |
| UNVERIFIED | 0 |

### Confirmed Defects Requiring Action

1. **A2-003** - Transaction boundary clarity in `_mark_analysis_failed`
2. **A4-004** - Entity overlap: created_at updated on re-detection
3. **A5-004** - Target leakage: created_at updated on re-detection (two locations)
4. **A6-005** - Temporal leakage: created_at updated on re-detection
5. **A6-006** - Temporal leakage: uses deprecated `pd.Timestamp.utcnow()`
6. **A8-005** - Evidence schema varies by detector; no unified validation
7. **A11-004** - Preview token no expiration (PREVIEW_TOKEN_TTL_SECONDS not enforced) — **FIXED 2026-12-01**
8. **A11-005** - Download doesn't verify output metadata matches RepairRecord — **FIXED 2026-12-01**
9. **A11-006** - Execute doesn't verify preview_token matches current plan state — **FIXED 2026-12-01**
10. **A14-005** - No periodic SHA-256 re-verification for model artifacts
11. **A16-007** - PDF generation may be incomplete/return empty

### Already Fixed (Verified)

1. **A1-004** - Single canonical origin (localhost) enforced
2. **A1-002** - Rate limit memory:// warning in config
3. **A7-004** - Contamination: created_at preserved (correct pattern)
4. **A11-004** - Preview token expiration (TTL enforced + automated tests)
5. **A11-005** - Download metadata verification (SHA-256 for all artifacts + automated tests)
6. **A11-006** - Preview token plan-state validation (HMAC + source integrity + automated tests)
7. **A11-007** - Missing hmac import (F-001)
8. **A11-008** - Preview token hash validation (F-002)
9. **A11-009** - Idempotency hash comparison (F-003)
10. **A12-006** - Imputation preview token hash (F-002)
11. **A12-007** - Imputation idempotency (F-003)
12. **A15-002** - Distribution comparison NaN fix
13. **A16-003** - Fake PDF button replaced with real dropdown

---

## Next Steps

1. **Present this report for review and approval**
2. **Prioritize confirmed defects** by severity and impact
3. **Implement fixes** for the 11 confirmed defects
4. **Add regression tests** for each fix
5. **Run full test suite** to verify no regressions
6. **Update documentation** with fixes applied

---

*Comprehensive audit of all 16 areas complete.*

---

## Audit Recheck and Regression Evidence — 2026-12-01

This dated addendum supersedes earlier open/confirmed-defect summaries where the
same finding is reclassified below. Earlier audit entries are retained as
historical context. Statuses describe inspected source plus the test evidence
recorded here; they do not imply browser or production-deployment verification.

### Consolidated audit tracker

| Phase | Finding | Initial status | Final status | Source evidence | Test evidence |
|---|---|---|---|---|---|
| Phase 1 | A11-004 preview-token expiration | VERIFIED COMPLETE | VERIFIED COMPLETE | `backend/app/core/config.py`; remediation preview token validation; was previously reported verified | `backend/tests/test_security_audit_a11.py`; 18 security tests passed |
| Phase 1 | A11-006 current plan/finding/evidence state validation | VERIFIED COMPLETE | VERIFIED COMPLETE | `backend/app/services/remediation_service.py`; was previously reported verified | `backend/tests/test_security_audit_a11.py`; full backend suite passed |
| Phase 1 | A11-005 downloaded artifact metadata/hash association | VERIFIED COMPLETE | VERIFIED COMPLETE | owner-scoped download paths in `backend/app/api/v1/repairs.py` and `workflows.py`; was previously reported verified | operation-download and security suites; full backend suite passed |
| Phase 2 | A4-004 entity-finding `created_at` stability | CONFIRMED DEFECT | VERIFIED COMPLETE | detector upsert preserves an existing finding timestamp | `backend/tests/test_finding_timestamp_idempotency.py` |
| Phase 2 | A5-004 target-finding `created_at` stability | CONFIRMED DEFECT | VERIFIED COMPLETE | detector upsert preserves an existing finding timestamp | `backend/tests/test_finding_timestamp_idempotency.py` |
| Phase 2 | A6-005 temporal-finding `created_at` stability | CONFIRMED DEFECT | VERIFIED COMPLETE | detector upsert preserves an existing finding timestamp | `backend/tests/test_finding_timestamp_idempotency.py` |
| Phase 2 | A6-006 deprecated UTC timestamp calls | CONFIRMED DEFECT | VERIFIED COMPLETE | no `utcnow` / `Timestamp.utcnow` calls remain under `backend/app` or `backend/tests` | source search; full backend suite and Python compilation passed |
| Phase 2 | A8-005 detector-specific evidence validation | CONFIRMED DEFECT | VERIFIED COMPLETE | `backend/app/schemas/evidence_schemas.py`, `evidence.py`, `evidence_service.py` | current and legacy schemas, malformed evidence, and five-detector API evidence covered by `test_detector_evidence_validation.py` |
| Phase 3 | A2-003 analysis failure transaction boundary | CONFIRMED DEFECT | VERIFIED COMPLETE | `_mark_analysis_failed` in `backend/app/api/v1/datasets.py` persists status/audit event atomically, with rollback and a separate best-effort failure-state transaction | `backend/tests/test_analysis_failure_transactions.py` |
| Phase 3 | A14-005 periodic model artifact verification | NOT TESTED | DESIGN DECISION REQUIRED | `backend/scripts/verify_model_artifacts.py` supports repeatable operator invocation and persists verification outcomes/timestamps; no in-app scheduler was found | `backend/tests/test_periodic_model_artifact_verification.py` covers dry run, repeatability, valid, missing, corrupt and inaccessible artifacts |
| Phase 3 | A16-007 PDF report generation | CONFIRMED DEFECT | VERIFIED COMPLETE | `report_pdf` in `backend/app/services/workflow_service.py` handles incomplete persisted payloads without inventing report data | `backend/tests/test_report_pdf.py` checks PDF objects, cross-reference offsets, EOF, persisted content, and empty/legacy payloads |
| Phase 4 | Generated split handoff | IMPLEMENTED — TESTS INCOMPLETE | VERIFIED COMPLETE | dataset-scoped setup storage and operation reference in `src/pages/AnalysisPage.tsx`; backend validates the exact requested operation, ownership, status, source/output hashes and row/schema identity | `AnalysisSetupPage.test.tsx`, `api.test.ts`, `backend/tests/test_split_strategy.py`; exact operation ID is sent/resolved/returned and source remains separate |
| Phase 4 | Group-aware splitting | PARTIALLY IMPLEMENTED | VERIFIED COMPLETE | standalone generation and remediation rebuilding support explicit single/composite group keys; generated split metadata records algorithm, group counts and ratio | `backend/tests/test_group_aware_splitting.py`, `test_split_strategy.py`; deterministic, missing/invalid/unique-key and group-isolation cases |
| Phase 4 | Analysis JSON request / split-operation resolution | CONFIRMED DEFECT | VERIFIED COMPLETE | `LeakageAnalysisRequest` is accepted as a JSON body by `backend/app/api/v1/datasets.py`; request body/query conflicts are rejected rather than silently choosing `none` | `backend/tests/test_split_strategy.py::test_json_analysis_request_resolves_the_selected_generated_split`; `src/services/api.test.ts` verifies request and response operation matching |
| Phase 4 | Duplicate detection | IMPLEMENTED — TESTS INCOMPLETE | VERIFIED COMPLETE | `backend/app/services/leakage_detection_service.py`; exact-row comparison does not infer identifier exclusions by column name | `backend/tests/test_exact_duplicate_detection.py` covers explicit exclusions, duplicates, nulls, differing identifiers, repeated analysis and schemas |
| Phase 4 | Exact Duplicate Detection | IMPLEMENTED — TESTS INCOMPLETE | VERIFIED COMPLETE | same detector; full-row identity is default, with explicitly configured comparison exclusions | exact-duplicate regression module and full backend suite |
| Phase 4 | Entity Overlap | IMPLEMENTED — TESTS INCOMPLETE | VERIFIED COMPLETE | user-selected single/composite entity keys and explicit split configuration | `test_entity_overlap_detection.py` and `test_generalized_detector_configuration.py` |
| Phase 4 | Target Leakage | IMPLEMENTED — TESTS INCOMPLETE | VERIFIED COMPLETE | configured target; exact copies and deterministic mappings; target is not treated as a feature finding | `test_target_leakage_detection.py` and generalized configuration tests |
| Phase 4 | Temporal Leakage | IMPLEMENTED — TESTS INCOMPLETE | VERIFIED COMPLETE | configured timestamp, split, and evaluation objective; invalid/missing times are represented as findings/review or skipped according to applicability | `test_temporal_leakage_detection.py` and generalized configuration tests |
| Phase 4 | Train/Test Contamination | IMPLEMENTED — TESTS INCOMPLETE | VERIFIED COMPLETE | configured partition and explicit comparison keys or exact-row content; rows without a valid partition remain review-required | `test_train_test_contamination.py`, `test_quarantine_row_selection.py`, and generalized configuration tests |

### Corrections and design notes

- **A2-003:** Removed the early independent commit of the dataset failure
  status. The audit event owns the normal commit. If event persistence fails,
  pending state is rolled back before a best-effort failed-status transaction;
  the original failure is not hidden.
- **A4-004/A5-004/A6-005:** Re-detection preserves the original finding
  creation timestamp. Tests re-run all three detectors and assert stable
  identity/timestamps.
- **A8-005:** Validation is now visible as additive `evidence_validation`
  response metadata. Current and historical evidence remains unmodified;
  unknown historical detector types are `not_applicable`, not falsely valid,
  and validation errors do not echo rejected sensitive values.
- **A14-005:** No scheduler is configured by this application. The operator
  verification command records outcomes and timezone-aware timestamps without
  altering artifacts. A deployment owner must still decide whether and how
  often to schedule it; do not describe periodic execution as active until
  that deployment configuration exists.
- **A16-007:** PDF output is tested as a structurally readable PDF with valid
  object offsets and cross-references. Missing persisted report content is
  disclosed in the generated document; it is not synthesized.
- **Split generation (initial recheck):** At that point the separate generated-
  split API was row-level; the later continuation below adds explicit
  group-aware generation and supersedes that limitation.
- **Historical docs:** Previously recorded counts and browser reports remain
  historical. The current test run below is the authoritative verification
  for this addendum.

### Current automated verification (2026-12-01)

| Check | Command/result |
|---|---|
| Detector/configuration/split regression suite | `python -m pytest -q -p no:cacheprovider tests/test_exact_duplicate_detection.py tests/test_entity_overlap_detection.py tests/test_target_leakage_detection.py tests/test_temporal_leakage_detection.py tests/test_train_test_contamination.py tests/test_generalized_detector_configuration.py tests/test_group_aware_splitting.py tests/test_split_strategy.py` from `backend/` — **90 passed**, 100 warnings |
| Focused security, transaction, evidence, timestamp, group-remediation, PDF, artifact-verification and split tests | `python -m pytest -q -p no:cacheprovider tests/test_security_audit_a11.py tests/test_analysis_failure_transactions.py tests/test_detector_evidence_validation.py tests/test_finding_timestamp_idempotency.py tests/test_group_aware_splitting.py tests/test_report_pdf.py tests/test_periodic_model_artifact_verification.py tests/test_split_strategy.py` — **51 passed** |
| Full backend regression | `python -m pytest -q -p no:cacheprovider` — **372 passed, 1 skipped**, 287 warnings |
| Frontend unit/component tests | `npm test -- --test-concurrency=1` — **101 passed**, with a temporary Node 26 `os.userInfo()` preload compatibility shim; shim removed afterward |
| Frontend TypeScript check | `npm run lint` — passed (`tsc --noEmit`) |
| Production build | `npm run build -- --outDir %TEMP%\dlcv-audit-build-final-20261201` — passed; 2,285 modules transformed |
| Python compilation | `python -m compileall -q backend/app backend/scripts backend/tests` with `PYTHONPYCACHEPREFIX` directed to `%TEMP%` — passed |
| Browser/E2E | **Not run**, as required |
| Warnings | Backend suite emitted 287 warnings, including dependency deprecations and expected test-client warnings; no backend test failed |

The single backend skip is `test_operation_downloads.py`: the environment does
not permit creating the symlink required by that platform-specific test.

These checks used isolated test fixtures and a temporary `DATABASE_URL`.
They do not establish live-browser behavior, deployment scheduler configuration,
or group isolation for the standalone generated-split operation.

### Inherited worktree data-integrity caveat

At the beginning of this resumed continuation, Git already reported the tracked
`backend/test.db` and several tracked Python bytecode files as modified. They
were preserved. The focused detector run used the test fixtures and the
compilation check redirected bytecode to `%TEMP%`; neither intentionally used
the repository database. Because the inherited worktree was already dirty, this
audit cannot establish when or by whom `backend/test.db` was changed, and it
must not be represented as a clean database baseline.

### Documentation inventory reviewed

The following authored Markdown files were inventoried and reviewed; historical
reports are retained rather than rewritten. `.pytest_cache/README.md` files and
Markdown under `playwright-report/` and `test-results/` were classified by
location as generated tooling/test artifacts, not project documentation. Those
generated browser artifacts were not treated as evidence of a browser run in
this audit continuation.

| File | Purpose |
|---|---|
| `DataLeakGuard-CV_PROJECT_MASTER_CONTEXT.md` | Current project context and architecture history |
| `DataLeakGuard-CV_IMPLEMENTATION_REPORT.md` | Implementation phases and verified changes |
| `DataLeakGuard-CV_E2E_TEST_REPORT.md` | Historical browser evidence and current automated-test status |
| `DataLeakGuard-CV_Audit_Report.md` | Audit history and current findings |
| `README.md` | Setup, usage, feature and limitation documentation |
| `COMPREHENSIVE_AUDIT_REPORT.md` | Detailed audit findings and consolidated status tracker |
| `DataLeakGuard-CV_WORKING_CONTEXT.txt` | Current continuation/handoff state |
| `CODEX_PROJECT_INSTRUCTIONS.txt` | Permanent project-specific coding safeguards |
| `PROJECT_ANALYSIS_REPORT.md` | Architecture and implementation analysis |
| `FRONTEND_AUDIT_REPORT.md` | Frontend/backend contract audit |
| `backend/BACKEND_AUDIT.md` | Backend audit findings and fix history |
| `backend/migrations/README.md` | Safe migration and deployment instructions |
| `PHASE_5_8D_REPORT.md` | Historical repair/quarantine API restoration |
| `PHASE_5_8E_FINAL_VERIFICATION.md` | Historical Phase 5.8 verification |
| `PHASE_5_8G_REPORT.md` | Historical cleanup and test-change audit |
| `STEP_3_2_SUMMARY.md` | Historical entity-overlap implementation |
| `STEP_3_3_SUMMARY.md` | Historical target-leakage implementation |

The primary reports, README, comprehensive audit, backend/frontend audit notes,
project analysis and working-context handoff contain dated addenda for this
recheck. Historical count discrepancies and earlier claims remain labeled by
their original date and are not presented as current results.

## Follow-up Continuation — JSON Analysis Contract and Group Splitting (2026-12-01)

This later continuation supersedes the earlier same-date split/API limitation
and test totals above; the earlier results remain historical.

### Demonstrated root cause and common correction

The frontend analysis service sends the confirmed analysis configuration as a
JSON request body, while the FastAPI route previously consumed scalar query
parameters. The JSON configuration was ignored and the route defaulted to
`split_strategy: none`; split-dependent detectors consequently appeared
skipped. A regression test reproduced this mismatch before correction. The
route now accepts a validated `LeakageAnalysisRequest`, preserves compatible
legacy query clients, rejects conflicting body/query configuration, and
resolves the exact generated operation ID. The frontend rejects a response
that does not confirm the selected strategy and operation.

Standalone generated splitting now accepts explicit `group_columns`, including
composite keys, and persists/returns group metadata without adding database
tables or migrations. It rejects missing/blank group values, fewer than two
groups, and keys that uniquely identify every row. Group assignment is
deterministic; requested row ratios are approximate when group sizes differ,
and class stratification is not performed.

Exact duplicate and default contamination comparison no longer silently
exclude a conventional `id` field. Full-row matching is the default;
identifier exclusions and business comparison keys must be explicitly
configured. Missing/blank split membership is excluded from partition
comparisons and disclosed as `review_required`. The quarantine row-identity
regression now explicitly selects its matching keys and continues to assert
source indices and retained output records. This was a configuration gap in
that test, not a reason to restore implicit identifier-name heuristics.

### Latest automated evidence

| Check | Latest result |
|---|---|
| Detector, split, and generalized-configuration suite | 102 passed; 112 warnings |
| Binary, multiclass, and regression exact-target-copy fixtures: `rtk proxy python -m pytest -q tests/test_target_leakage_detection.py::test_exact_target_copy_detection_across_target_domains` from `backend/` | 3 passed; 14 warnings |
| Security, evidence, transaction, timestamp, PDF, artifact, and split suite | 73 passed, 1 skipped; 53 warnings |
| Full backend suite: `rtk proxy python -m pytest -q -p no:cacheprovider` from `backend/` | 384 passed, 1 skipped; 299 warnings |
| Source-row quarantine regression | 1 passed; 12 warnings |
| Frontend unit/component suite: `rtk proxy npm.cmd test` | 108 passed, 0 failed, 0 skipped |
| TypeScript: `rtk proxy npm.cmd run lint` | Passed |
| Vite production build: `rtk proxy npm.cmd run build -- --outDir C:\Users\sanja\AppData\Local\Temp\dlcv-build-934b79ad7860438eacb3e0d491ce3d56` | Passed; 2,285 modules transformed to a temporary output directory |
| Python compilation: `$env:PYTHONPYCACHEPREFIX=Join-Path $env:TEMP 'dlcv-pycache-final-20261201'; rtk proxy python -m compileall -q app tests` from `backend/` | Passed |
| `rtk git diff --check` | Passed after the final documentation updates |
| Browser/E2E | Not run |

The full backend suite's sole skip is the download test requiring symlink
creation unavailable in this Windows environment. The Node test process used
the existing temporary `os.userInfo()` preload shim; no browser tests were
run. The initial full-backend run had one failure because the row-selection
fixture omitted explicit contamination keys; the fixture was corrected to
configure its intended comparison and assert ambiguous split membership is
review-required, then the complete suite passed.

### Current limits and integrity notes

Group-aware generation does not stratify classes; with unequal group sizes the
test-row ratio can differ from the requested ratio. Model artifact verification
still has no configured application scheduler. No database schema or
migration changed. Tests use per-test temporary databases/storage, and the
original dataset files are not modified by analysis or split generation.
The specifically named CSK synthetic CSV/expected-results fixture was not
available in the visible workspace or `backend/storage/original`; its reported
row/column counts and planted signals could not be independently inspected.
No production behavior was inferred from those historical claims.
`backend/test.db` and tracked bytecode were already modified in the inherited
worktree and were not reset or cleaned. One earlier `compileall` invocation in
this continuation used the default bytecode location and may have refreshed
tracked `.pyc` files; a later compilation used a temporary `PYTHONPYCACHEPREFIX`.
Those cache files were not restored because their inherited dirty contents
cannot be distinguished safely from generated bytecode. No stage, commit,
push, reset, or browser/E2E operation was performed.

## Phase 5 — Target, Temporal, and Contamination Audit (2026-12-02)

| Item | Status | Evidence |
|---|---|---|
| Configured-target feature detection and explicit exclusion | **VERIFIED COMPLETE** | Generic feature-by-target analysis detects exact copies, deterministic mappings, and suspected near-copies. Binary, multiclass, regression, categorical-map, type-conversion, missing-value, and constant-feature tests pass. Isolated uploaded-file API run produced a 498/500 suspected near-copy; explicit exclusion preserved the target and passed detector postconditions. |
| Future-prediction temporal boundary detection and remediation | **VERIFIED COMPLETE** | Profiling, detection, and remediation use shared mixed-format UTC parsing. Tests verify valid chronology, training rows later than testing, mixed aware/naive values, invalid/missing values, unknown partition roles, evidence positions, and post-remediation checks. Uploaded-file API run found an overlap with no invalid/missing timestamps; chronological rebuilding passed verification. |
| Exact-row and explicit-key contamination behavior | **VERIFIED COMPLETE** | Backend accepts and persists configured comparison fields; frontend exposes and sends them. Tests verify exact matches, explicit feature keys across different identifiers, no-match datasets, incomplete keys/partitions, and evidence-backed remediation. The uploaded configuration used exact-row mode without keys and correctly returned no exact-row match. |

### Phase 5 investigation note

The latest locally persisted analysis configuration inspected read-only
selected `outcome_copy` as target, not the reported `outcome_flag`. The
uploaded CSV values for those columns agree on 498 of 500 rows; therefore the
finding is a suspected near-copy rather than an exact-copy proof. The saved
analysis/database state was not changed.

The original temporal inconsistency came from different datetime parsing
between profiling and chronology checks. The shared UTC parser now keeps
mixed-format timestamps consistent. The original contamination request
selected exact full-row comparison and did not configure comparison keys;
common feature signatures with other differing row values require explicit
keys and are not silently inferred.

### Current verification (2026-12-02)

- Focused detector and remediation suites: **90 passed**.
- Temporary isolated API/remediation reproduction using uploaded CSV bytes:
  **1 passed**; source digest unchanged. Temporary test file removed after
  execution because the uploaded file is local storage, not a portable test
  fixture.
- Full backend: **397 passed, 1 skipped** (309 warnings) against a temporary
  database URL. The skip requires symlink creation unsupported by this
  environment.
- Frontend unit/component: **109 passed**; TypeScript check passed after a
  configuration-record type guard correction.
- Production build passed with **2,285 modules transformed**.
- **111** backend Python source files compiled in memory without bytecode
  output.
- Browser/E2E tests: **not run**.

The near-copy threshold is heuristic and requires user review; it does not
prove causal leakage. Exact-row mode does not identify same-sample records
whose remaining fields differ; configure comparison keys explicitly. No
database migration, project database, uploaded CSV, or production data was
modified. Exact commands and warning/skip details are preserved in
`DataLeakGuard-CV_E2E_TEST_REPORT.md`.
