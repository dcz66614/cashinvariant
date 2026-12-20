# Third-party notices

Scope: this inventory covers **all 47 packages pinned in
[requirements.lock](requirements.lock)** — the direct runtime and
development dependencies and every transitive dependency they pull in.
License names follow the metadata of the installed distributions.

Generated with `.venv/bin/python scripts/generate_notices.py`, which reads
the pins from requirements.lock and the license metadata via
`importlib.metadata`. Re-run it after any lock change.

| Package | Version | Scope | License |
| --- | --- | --- | --- |
| altair | 6.4.0 | Transitive | BSD-3-Clause |
| annotated-types | 0.8.0 | Transitive | MIT |
| anyio | 4.16.0 | Transitive | MIT |
| attrs | 26.1.0 | Transitive | MIT |
| build | 1.6.1 | Direct (development) | MIT |
| certifi | 2026.11.20 | Transitive | MPL-2.0 |
| charset-normalizer | 3.5.3 | Transitive | MIT |
| click | 8.5.1 | Transitive | BSD-3-Clause |
| h11 | 0.16.0 | Transitive | MIT |
| hypothesis | 6.177.1 | Direct (development) | MPL-2.0 |
| idna | 3.22 | Transitive | BSD-3-Clause |
| iniconfig | 2.3.1 | Transitive | MIT |
| itsdangerous | 2.2.0 | Transitive | BSD License |
| Jinja2 | 3.1.6 | Transitive | BSD License |
| jsonschema | 4.26.0 | Transitive | MIT |
| jsonschema-specifications | 2025.9.1 | Transitive | MIT |
| MarkupSafe | 3.0.4 | Transitive | BSD-3-Clause |
| narwhals | 2.31.0 | Transitive | MIT |
| numpy | 2.5.5 | Transitive | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| packaging | 26.4 | Transitive | Apache-2.0 OR BSD-2-Clause |
| pandas | 3.1.2 | Transitive | BSD-3-Clause |
| pillow | 13.0.0 | Transitive | MIT-CMU |
| plotly | 6.9.0 | Direct (runtime) | MIT |
| pluggy | 1.7.0 | Transitive | MIT |
| protobuf | 7.37.1 | Transitive | BSD-3-Clause |
| pyarrow | 26.0.1 | Transitive | Apache-2.0 |
| pydantic | 2.14.4 | Direct (runtime) | MIT |
| pydantic_core | 2.50.5 | Transitive | MIT |
| pydeck | 0.9.4 | Transitive | Apache License 2.0 |
| Pygments | 2.21.0 | Transitive | BSD-2-Clause |
| pyproject_hooks | 1.3.3 | Transitive | MIT |
| pytest | 9.2.0 | Direct (development) | MIT |
| python-dateutil | 4.0.0 | Transitive | BSD-3-Clause |
| python-multipart | 0.0.37 | Transitive | Apache-2.0 |
| referencing | 0.37.0 | Transitive | MIT |
| requests | 2.34.2 | Transitive | Apache-2.0 |
| rpds-py | 2026.9.1 | Transitive | MIT |
| sortedcontainers | 2.4.0 | Transitive | Apache 2.0 |
| starlette | 1.11.2 | Transitive | BSD-3-Clause |
| streamlit | 1.68.0 | Direct (runtime) | Apache-2.0 |
| typing-inspection | 0.4.5 | Transitive | MIT |
| typing_extensions | 4.16.0 | Transitive | PSF-2.0 |
| tzdata | 2026.6 | Transitive | Apache-2.0 |
| urllib3 | 2.8.1 | Transitive | MIT |
| uvicorn | 0.58.0 | Transitive | BSD-3-Clause |
| watchdog | 7.1.1 | Transitive | Apache-2.0 |
| websockets | 17.4 | Transitive | BSD-3-Clause |

Pip installs these dependencies separately. Their own distribution terms
apply.
