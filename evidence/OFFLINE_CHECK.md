# T013 offline check

```text
cwd=/home/hatch/workspace/p052-establishment/P052-cashinvariant
base_commit=10e1a4ebf46188df6dd5f6e3fba0665e272991cf
start=2026-12-20T01:00:32+00:00
$ /home/hatch/workspace/p052-establishment/P052-cashinvariant/.venv/bin/python scripts/verify_s0.py --seed 20261129
Golden inventory: 14 fixtures, expected IDs A–N: True
Searched 15 source/config files and 14 generated HTML exports for external URLs and resource directives.
Checked Python import roots and telemetry opt-out.
No matches or disallowed imports.
scan_exit=0
end=2026-12-20T01:00:39+00:00
```

Socket/DNS interception test exit 0. [Raw interception log](T013_OFFLINE.log). [Offline browser capture from T012](SCREENSHOTS/T012-offline-HTML.png).
