#!/usr/bin/env python3
"""Independent release-identity verifier for P052 CashInvariant.

Run inside the extracted source-release.zip directory:

    python scripts/verify_release.py [--bundle-sha256 <hex>]

Standard library only. It closes the release identity chain without git:

(a) the extracted member set equals manifest "files" plus the two
    self-excluded identity files (release/RELEASE_MANIFEST.json and
    SHA256SUMS.txt), allowing only the declared binary artifacts as
    extra files when the reviewer places them next to the extraction;
(b) every manifest file's SHA-256 and byte count match the manifest;
(c) every manifest file's git blob hash, recomputed locally as
    sha1("blob <len>\\0" + content), matches the manifest "git_blob";
(d) the git tree hash recomputed from all manifest blobs (files plus
    excluded_from_zip) equals the manifest "freeze_tree", so the
    extracted sources are exactly the frozen git tree;
(e) the manifest SHA-256 recorded in SHA256SUMS.txt matches the
    manifest on disk, and the wheel/sdist lines agree with the
    manifest "artifacts";
(f) when the wheel, sdist or git bundle are present in ./release, the
    current directory or the parent directory, their SHA-256 values
    are checked (the bundle against --bundle-sha256 when supplied).

Exit code 0 means every check passed.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

MANIFEST_REL = "release/RELEASE_MANIFEST.json"
SUMS_REL = "SHA256SUMS.txt"


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def blob_hash(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\x00"
    return hashlib.sha1(header + data).hexdigest()


def tree_hash(entries):
    """Recompute a git tree hash from (path, mode, blob_hex) entries."""
    # Build a nested dict: name -> ("blob", mode, hex) or ("tree", dict).
    root = {}
    for path, mode, blob in entries:
        parts = path.split("/")
        node = root
        for part in parts[:-1]:
            if part not in node:
                node[part] = ("tree", {})
            node = node[part][1]
        node[parts[-1]] = ("blob", mode, blob)

    def sort_key(item):
        name, value = item
        return name + "/" if value[0] == "tree" else name

    def hash_node(node):
        body = b""
        for name, value in sorted(node.items(), key=sort_key):
            if value[0] == "tree":
                child = hash_node(value[1])
                body += b"40000 " + name.encode("utf-8") + b"\x00" + bytes.fromhex(child)
            else:
                body += value[1].encode("ascii") + b" " + name.encode("utf-8") + b"\x00" + bytes.fromhex(value[2])
        header = b"tree " + str(len(body)).encode("ascii") + b"\x00"
        return hashlib.sha1(header + body).hexdigest()

    return hash_node(root)


def list_members(root: Path):
    members = []
    for path in sorted(root.rglob("*")):
        if path.is_dir():
            continue
        rel = path.relative_to(root).as_posix()
        if "__pycache__" in rel.split("/") or rel.endswith((".pyc", ".pyo")):
            continue
        members.append(rel)
    return members


def find_artifact(root: Path, rel_path: str):
    name = Path(rel_path).name
    candidates = [
        root / rel_path,
        root / "release" / name,
        root / name,
        root.parent / name,
        root.parent / "release" / name,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="extracted release directory (default: cwd)")
    parser.add_argument("--manifest", default=MANIFEST_REL)
    parser.add_argument("--bundle-sha256", default=None,
                        help="expected SHA-256 of the git bundle, from the R3 review package")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    results = []

    def report(check, ok, detail):
        results.append(ok)
        print(f"[{'PASS' if ok else 'FAIL'}] ({check}) {detail}")

    manifest_path = root / args.manifest
    if not manifest_path.is_file():
        print(f"VERIFY_RELEASE: FAIL manifest not found: {manifest_path}")
        return 1
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    files = {entry["path"]: entry for entry in manifest["files"]}
    excluded = {entry["path"]: entry for entry in manifest.get("excluded_from_zip", [])}
    self_excluded = list(manifest.get("self_excluded", [MANIFEST_REL, SUMS_REL]))
    bundle_rel = manifest.get("bundle", {}).get("path", "release/P052-cashinvariant.bundle")
    zip_rel = manifest.get("zip", {}).get("path", "release/source-release.zip")
    allowed_extras = set(excluded) | {bundle_rel, zip_rel}

    # (a) member set
    members = list_members(root)
    expected = set(files) | set(self_excluded)
    missing = sorted(expected - set(members))
    extras = sorted(set(members) - expected - allowed_extras)
    ok_a = not missing and not extras
    detail_a = f"members={len(members)} expected={len(expected)}"
    if missing:
        detail_a += f" missing={missing}"
    if extras:
        detail_a += f" unexpected={extras}"
    report("a", ok_a, detail_a)

    # (b) sha256 + size, (c) git blob hash
    bad_b, bad_c = [], []
    for rel, entry in sorted(files.items()):
        path = root / rel
        if not path.is_file():
            bad_b.append(rel)
            bad_c.append(rel)
            continue
        data = path.read_bytes()
        if sha256_hex(data) != entry["sha256"] or len(data) != entry["bytes"]:
            bad_b.append(rel)
        if blob_hash(data) != entry["git_blob"]:
            bad_c.append(rel)
    report("b", not bad_b, f"sha256/bytes checked={len(files)}" + (f" mismatches={bad_b}" if bad_b else ""))
    report("c", not bad_c, f"git blob hashes checked={len(files)}" + (f" mismatches={bad_c}" if bad_c else ""))

    # (d) freeze tree recomputation from manifest blobs
    entries = [(e["path"], e.get("mode", "100644"), e["git_blob"]) for e in manifest["files"]]
    entries += [(e["path"], e.get("mode", "100644"), e["git_blob"]) for e in manifest.get("excluded_from_zip", [])]
    recomputed = tree_hash(entries)
    ok_d = recomputed == manifest["freeze_tree"]
    report("d", ok_d, f"recomputed_tree={recomputed} freeze_tree={manifest['freeze_tree']} "
                       f"freeze_commit={manifest['freeze_commit']}")

    # (e) SHA256SUMS agreement
    sums_path = root / SUMS_REL
    bad_e = []
    sums = {}
    if not sums_path.is_file():
        bad_e.append(f"{SUMS_REL} missing")
    else:
        for line in sums_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            digest, _, rel = line.partition("  ")
            if not rel:
                digest, _, rel = line.partition(" ")
            sums[rel.lstrip("*")] = digest
        if sums.get(MANIFEST_REL) != sha256_hex(manifest_bytes):
            bad_e.append("manifest sha256 in SHA256SUMS.txt does not match manifest on disk")
        for artifact in manifest.get("artifacts", []):
            if sums.get(artifact["path"]) != artifact["sha256"]:
                bad_e.append(f"SHA256SUMS.txt line for {artifact['path']} disagrees with manifest artifacts")
    report("e", not bad_e, "SHA256SUMS.txt agrees with manifest" if not bad_e else "; ".join(bad_e))

    # (f) binary artifacts when present
    bad_f, notes_f = [], []
    for artifact in manifest.get("artifacts", []):
        found = find_artifact(root, artifact["path"])
        if found is None:
            notes_f.append(f"{artifact['path']}: not present, skipped")
        elif sha256_hex(found.read_bytes()) != artifact["sha256"]:
            bad_f.append(f"{artifact['path']}: sha256 mismatch at {found}")
        else:
            notes_f.append(f"{artifact['path']}: sha256 OK ({found})")
    bundle_found = find_artifact(root, bundle_rel)
    if bundle_found is None:
        notes_f.append(f"{bundle_rel}: not present, skipped")
    else:
        actual = sha256_hex(bundle_found.read_bytes())
        if args.bundle_sha256:
            if actual != args.bundle_sha256:
                bad_f.append(f"bundle sha256 mismatch: actual={actual}")
            else:
                notes_f.append(f"bundle sha256 OK ({bundle_found})")
        else:
            notes_f.append(f"bundle present, sha256={actual} (pass --bundle-sha256 to enforce)")
    report("f", not bad_f, "; ".join(notes_f + bad_f))

    passed = all(results)
    print(f"VERIFY_RELEASE: {'PASS' if passed else 'FAIL'} "
          f"project={manifest.get('project')} version={manifest.get('package_version')} "
          f"freeze_commit={manifest['freeze_commit']} files={len(files)}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
