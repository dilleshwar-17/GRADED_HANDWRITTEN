# Security Validation Report

**Date:** Fri Dec 11 2026  
**Test suite:** `tests/test_auth.py` (13 tests) + `tests/test_api.py` upload validation

## Implemented Controls

| Control | Implementation | Verified |
|---------|----------------|----------|
| Password hashing | PBKDF2-HMAC-SHA256, 260k iterations, per-user salt | ✅ roundtrip + wrong-password tests |
| No plaintext storage | Only hash + salt in DB | ✅ test asserts hash != password |
| Salt uniqueness | Random 16-byte salt per user | ✅ same password -> different hash |
| Session tokens | 32-byte URL-safe random; SHA-256 hash stored server-side | ✅ login/logout tests |
| Token revocation | Server-side revoked flag | ✅ logout invalidates token |
| Token expiry | `SESSION_HOURS` (default 12) | ✅ expiry checked on every request |
| Role-based access | `require_role()` dependency | ✅ roles stored and returned |
| Student isolation (IDOR) | Server-side session identity; never trusts client IDs | ✅ student A cannot see B's results |
| Unpublished result hiding | `is_published == 1` filter | ✅ hidden before publish |
| File type validation | Allow-list (.pdf/.png/.jpg/.jpeg/.txt) | ✅ .exe rejected (415) |
| Empty file rejection | 400 when file is empty | ✅ |
| Upload size limit | 10 MB default (`MAX_UPLOAD_BYTES`) | ✅ |
| Path traversal protection | Server-generated hash filenames only | ✅ user filename never used as path |
| Original preservation | Write only if file absent | ✅ no overwrite |
| Secret redaction | Auth responses exclude hash/salt/token hash | ✅ tests assert no hash in response |

## Test Results

```
tests/test_auth.py ................ 13 passed
tests/test_api.py ................. passed (incl. invalid file type)
```

## Known Gaps (honest assessment)

| Gap | Risk | Recommendation |
|-----|------|----------------|
| Teacher/admin endpoints not yet token-protected everywhere | Medium | Add `require_role("teacher","admin")` dependencies to mutation endpoints before production |
| No rate limiting on login | Medium | Add slow-down/backoff for repeated failures |
| No CSRF protection (bearer tokens, not cookies) | Low | Bearer-token flow is not CSRF-susceptible; revisit if cookies are introduced |
| No HTTPS enforcement | Medium | Deploy behind a TLS reverse proxy |
| `allow_origins=["*"]` in CORS | Low-Medium | Restrict to known frontend origins |
| API keys in `.env` (gitignored) | Low | Use OS keychain or secret manager for production |
| SQLite (no row-level security) | Medium | Move to PostgreSQL with RLS for multi-tenant production |

## Verdict

Core authentication and **student result isolation are implemented and
verified by passing tests**. The application is suitable for a controlled
teacher acceptance test on a trusted network. It is **not yet
production-grade** until the gaps above (especially rate limiting, CORS
restriction, TLS, and token protection on teacher endpoints) are closed.
