# T017 re-freeze record — P052 CashInvariant 1.0.1 (R1-01)

Date: 2026-12-20. Purpose: close final-review R1 finding R1-01
(release identity not closable from the R1 attachments) by rebuilding
the freeze so a reviewer holding only the R2 package attachments
(source ZIP, git bundle, wheel, sdist) can verify the release
identity end to end. No `src/` business logic changed; only the
version strings (1.0.0 → 1.0.1), the release verifier, the release
guide and the review packs.

## Identity chain design

A manifest inside a git tree cannot contain that tree's own commit
or tree hash (the hash would change the manifest). The chain is
therefore layered, and each layer is anchored by the next:

1. **Content commit** `6c677f910445aa8646e3c4eba3518d4b3c7fd479` —
   version 1.0.1 (`pyproject.toml`, `src/cashinvariant/__init__.py`,
   `README.md`), rewritten `scripts/verify_release.py`, rewritten
   `release/README.md`, regenerated review packs, old 1.0.0 release
   artifacts removed.
2. **Freeze commit F** `d7e530926f7808d526403426aa1494aa74289364` —
   adds the wheel and sdist built from the content tree
   (`python -m build`). Freeze tree
   `f9989ce1a00464855733ff87a2e67b760c5c740d`, 141 files.
3. **`release/RELEASE_MANIFEST.json`** — generated from F after the
   freeze: per-file `{path, bytes, sha256, git_blob, mode}` for the
   139 non-binary freeze-tree files (`files`), the wheel and sdist
   under `excluded_from_zip` with their git blobs, `freeze_commit`,
   `freeze_tree`, `content_commit`, and `self_excluded` naming the
   manifest itself and `SHA256SUMS.txt` (post-freeze identity files,
   anchored by `SHA256SUMS.txt` and by the R2 package).
   SHA-256 `4fecb1ab96c64cce96490186d7f418a678b772eba793994731eb1fdfefe3079e`,
   37,107 bytes.
4. **`SHA256SUMS.txt`** — SHA-256 of the manifest, wheel and sdist
   (`sha256sum -c` format, paths relative to the repository root).
5. **`release/source-release.zip`** — freeze tree minus the wheel
   and sdist, plus the manifest and `SHA256SUMS.txt`: 141 members,
   439,846 bytes, SHA-256
   `959a76bd24f6aaa3fd75ffe7b60fd8dc46d1a50d65fddea7bef4924d5996766e`.
   The manifest, sums, verifier, release guide and review packs are
   all inside the ZIP (the R1 ZIP omitted them).
6. **Artifacts** — wheel `cashinvariant-1.0.1-py3-none-any.whl`
   44,437 bytes, SHA-256
   `8e5863355acbdc11052a92ad26f7be1fed74546f8eda5f4e2a6033090e213066`;
   sdist `cashinvariant-1.0.1.tar.gz` 87,548 bytes, SHA-256
   `c505aed9f3591d19ab68aad37b9385ce56a56e30167d96bb83d825245ad0691a`.
7. **Git bundle** — freeze bundle (contains F): SHA-256
   `b7a72ff4bf77932de0225f690c322a7c85f54a3b9d3273288ba538a8e60d09b2`,
   1,291,897 bytes. Final attachment bundle (contains F and the
   evidence commit `b515638d4f7d60152e420cbd2a62e61765fc5fa2`):
   SHA-256
   `70bd94c6fc8d08b2e280f615d3a3a6a175110315dd648b9fb2da7640464dfdfd`,
   2,734,299 bytes, verified in `evidence/T017_FINAL_BUNDLE.log`
   (clone → freeze-tree entries identical to the manifest;
   `verify_release.py --bundle-sha256 …` PASS in a fresh ZIP
   extraction). The final bundle is committed in the follow-up
   evidence commit that adds this log; a bundle cannot contain the
   commit that adds itself, so the bundle's HEAD is the evidence
   commit above.

`scripts/verify_release.py` (standard library only) closes the
chain inside the extracted ZIP: (a) member set equals manifest
`files` plus the two self-excluded files; (b) per-file SHA-256 and
size; (c) per-file git blob hash recomputed as
`sha1("blob <len>\0" + content)`; (d) git tree hash recomputed from
all manifest blobs (`files` + `excluded_from_zip`) equals
`freeze_tree`; (e) `SHA256SUMS.txt` agreement; (f) wheel/sdist/
bundle SHA-256 when present (bundle via `--bundle-sha256`).

## Measured verification (logs in this directory)

- (i) Extracted ZIP → `python scripts/verify_release.py`: PASS
  (a)–(f), exit 0, both plain and with artifacts + bundle hash
  (`T017_VERIFY_RELEASE.log`). Negative control: one appended byte
  in `README.md` → FAIL (b)/(c), exit 1 (`T017_TAMPER_NEGATIVE.log`).
- (ii) Bundle clone → `git ls-tree -r F` vs manifest: 141/141
  entries identical (path, mode, blob), tree hash equal
  (`T017_BUNDLE_LSTREE.log`).
- (iii) Extracted ZIP, fresh venv, editable install: **288 passed**
  (`T017_EDITABLE_PYTEST_CLI.log`).
- (iv) Wheel non-editable install (module loaded from
  site-packages): **288 passed** (`T017_WHEEL_PYTEST_CLI.log`).
- (v) CLI: CI-A exit 0 (PASS), CI-G exit 1 (FAIL), in both venvs.
- (vi) `verify_s0.py --seed 20261129` in the bundle clone at F:
  exit 0, T013 PASS; performance 10k events median 0.326s /
  P95 0.544s (gate 2s), 100k median 3.860s / P95 4.213s (gate 10s)
  (`T017_VERIFY_S0.log`, `T017_PERFORMANCE_RAW.csv`). Disclosure:
  the first full run under VM load failed the perf gate (10k P95
  2.341s; 100k median 13.501s, late runs 4.1–5.6s as load cleared);
  rerun on a quiet machine passed. Details in `T017_VERIFY_S0.log`.

Review packs regenerated for the freeze tree: 62 covered files
across `REVIEW_PACK_01..05.md`, coverage rule and per-file exclusion
reasons in `reviews/PACK_INDEX.md`.

R1 freeze (superseded): content `3c29d5f7888f8fd15d9fed219aed6c56ed5dfd10`,
T016 freeze `b33bca8e5441cacffa61eb55227a4712d7dd353c`,
source-release.zip SHA-256
`5d66b94208b31bea80a02787bfaf460a13fe16eaacfee5d2a221e598e8d006d7`.
