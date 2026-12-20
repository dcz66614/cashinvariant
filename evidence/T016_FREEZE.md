# T016 freeze record — P052 CashInvariant

- Freeze (content) commit: 3c29d5f7888f8fd15d9fed219aed6c56ed5dfd10
- source-release.zip: 714,494 bytes, 111 files, SHA-256 5d66b94208b31bea80a02787bfaf460a13fe16eaacfee5d2a221e598e8d006d7
- Manifest: release/RELEASE_MANIFEST.json (per-file SHA-256 for all 111 freeze files + artifacts)
- verify_release.py: PASS (zip contents byte-match manifest; artifact hashes match)
- sha256sum -c SHA256SUMS.txt: all OK
- Clean-clone check (unzip source-release.zip to fresh dir, new venv, pip install -e ".[dev]"): pytest 232 passed; CLI CI-G exit 1 (FAIL), CI-A exit 0 (PASS). Note: first clone attempt under /tmp failed with ENOSPC (512M tmpfs) during pip install — environment limit, rerun under workspace passed.
- Artifacts: release/cashinvariant-1.0.0-py3-none-any.whl, cashinvariant-1.0.0.tar.gz, release/P052-cashinvariant.bundle
- Review packs: reviews/PACK_INDEX.md + REVIEW_PACK_01..05.md (62 files)
- Windows: NOT_TESTED (Linux only; PowerShell commands in plan untested)
- Independent review: T014 R1 0P0/5P1/3P2/1P3 -> fixes -> T014-R2 S4 hold lifted (0P0/0P1/1P2/2P3) -> FIX-P052-06 closed P2-1/P3-1, P3-2 dispositioned in ADR-003.
