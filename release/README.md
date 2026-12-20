# CashInvariant 1.0.2 release — identity verification

This directory holds the frozen 1.0.2 release artifacts. The release
identity chain is designed so a reviewer holding only the R3 review
package and its attachments (this source ZIP, the git bundle, the
wheel and the sdist) can verify that the sources, the built artifacts
and the frozen git tree are one and the same release, without access
to the author's repository or Drive.

## The chain

1. The **freeze commit** `F` (full hash in
   `release/RELEASE_MANIFEST.json`, field `freeze_commit`) is a git
   commit whose tree (`freeze_tree`) contains every source, test,
   schema, script, document and evidence file of the release, plus
   the built wheel and sdist under `release/`. Its parent is the
   content commit (`content_commit`).
2. `release/RELEASE_MANIFEST.json` is generated from `F` after the
   freeze. For every file in the freeze tree it records the path,
   byte count, SHA-256 and git blob hash (the wheel and sdist are
   listed under `excluded_from_zip` because they ship as separate
   attachments, not inside the ZIP). The manifest itself and
   `SHA256SUMS.txt` are the two `self_excluded` identity files: they
   are generated after the freeze, so they are not part of the freeze
   tree; instead the manifest is anchored by `SHA256SUMS.txt` and by
   the SHA-256 values printed in the R3 review package.
3. `release/source-release.zip` contains exactly the freeze tree
   minus the binary artifacts (wheel, sdist), plus the manifest and
   `SHA256SUMS.txt`. `scripts/verify_release.py` inside the ZIP
   recomputes every hash and the git tree hash from the manifest
   blobs, so the ZIP alone proves it matches the frozen tree.
4. `release/P052-cashinvariant.bundle` is a git bundle containing
   the freeze commit. Its SHA-256 is recorded in the R3 review
   package (a bundle cannot contain its own hash), and
   `verify_release.py --bundle-sha256 <hex>` enforces it.

## Reviewer verification steps

Run these in a scratch directory containing the R3 attachments.

Step 1 — verify the ZIP against the manifest (no git needed):

```sh
sha256sum source-release.zip          # compare with the R3 package
mkdir verify && cd verify
unzip ../source-release.zip
cp ../cashinvariant-1.0.2-py3-none-any.whl ../cashinvariant-1.0.2.tar.gz \
   ../P052-cashinvariant.bundle release/
python scripts/verify_release.py --bundle-sha256 <bundle sha256 from the R3 package>
```

Expected: checks (a)–(f) all PASS and `VERIFY_RELEASE: PASS`,
exit code 0. Check (d) recomputes the git tree hash from the
manifest blob hashes and compares it with `freeze_tree`.

Step 2 — verify the frozen tree in git (bundle only):

```sh
git clone P052-cashinvariant.bundle clone-check
cd clone-check
git rev-parse <freeze_commit>^{tree}   # equals manifest freeze_tree
git ls-tree -r <freeze_commit>         # per-file blob hashes equal the manifest
```

Step 3 — verify behavior (either install mode):

```sh
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -e ".[dev]"      # or: pip install ../cashinvariant-1.0.2-py3-none-any.whl pytest hypothesis
python -m pytest -q                    # full suite
python -m cashinvariant audit examples/fixtures/CI-A-valid-buy.json --report out/CI-A.json   # exit 0
python -m cashinvariant audit examples/fixtures/CI-G-cash-update-dropped.json --report out/CI-G.json  # exit 1
```

## Rebuilding the artifacts

From the freeze commit tree, with development dependencies installed:

```sh
python -m build
```

This writes `dist/cashinvariant-1.0.2-py3-none-any.whl` and
`dist/cashinvariant-1.0.2.tar.gz`; the frozen copies live in
`release/` and their SHA-256 values are in the manifest and in
`SHA256SUMS.txt` (`sha256sum -c SHA256SUMS.txt` from the repository
root checks the manifest, wheel and sdist).
