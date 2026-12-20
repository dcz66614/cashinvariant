"""Regenerate THIRD_PARTY_NOTICES.md from requirements.lock and installed metadata.

Usage: .venv/bin/python scripts/generate_notices.py
"""

from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRECT = {
    "pydantic": "Direct (runtime)",
    "streamlit": "Direct (runtime)",
    "plotly": "Direct (runtime)",
    "pytest": "Direct (development)",
    "hypothesis": "Direct (development)",
    "build": "Direct (development)",
}


def license_name(dist: metadata.Distribution) -> str:
    meta = dist.metadata
    expression = meta.get("License-Expression")
    if expression:
        return expression.strip()
    declared = (meta.get("License") or "").strip()
    if declared and "\n" not in declared and len(declared) <= 80:
        return declared
    for classifier in meta.get_all("Classifier") or []:
        if classifier.startswith("License ::"):
            return classifier.rsplit("::", 1)[-1].strip()
    return declared.splitlines()[0][:80] if declared else "See package metadata"


def main() -> None:
    pins = []
    for line in (ROOT / "requirements.lock").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            name, version = line.split("==")
            pins.append((name, version))
    rows = []
    for name, version in pins:
        dist = metadata.distribution(name)
        assert dist.version == version, f"{name}: installed {dist.version} != locked {version}"
        rows.append(f"| {name} | {version} | {DIRECT.get(name.lower(), 'Transitive')} | {license_name(dist)} |")
    content = f"""# Third-party notices

Scope: this inventory covers **all {len(pins)} packages pinned in
[requirements.lock](requirements.lock)** — the direct runtime and
development dependencies and every transitive dependency they pull in.
License names follow the metadata of the installed distributions.

Generated with `.venv/bin/python scripts/generate_notices.py`, which reads
the pins from requirements.lock and the license metadata via
`importlib.metadata`. Re-run it after any lock change.

| Package | Version | Scope | License |
| --- | --- | --- | --- |
{chr(10).join(rows)}

Pip installs these dependencies separately. Their own distribution terms
apply.
"""
    (ROOT / "THIRD_PARTY_NOTICES.md").write_text(content, encoding="utf-8")
    print(f"wrote THIRD_PARTY_NOTICES.md with {len(rows)} packages")


if __name__ == "__main__":
    main()
