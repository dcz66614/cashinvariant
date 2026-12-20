# PACK_INDEX — P052 CashInvariant 1.0.2 (T018 re-freeze)

These packs reproduce the reviewable source of the 1.0.2 freeze tree
verbatim, for the R3 final review. The freeze commit, freeze tree
hash and per-file SHA-256/git-blob mapping are in
`release/RELEASE_MANIFEST.json` inside `source-release.zip`; run
`python scripts/verify_release.py` in the extracted ZIP to prove
the packs' sources are the frozen tree (see `release/README.md`).

## Coverage rule

Covered (reproduced verbatim in REVIEW_PACK_01..05, each with its
SHA-256): every `.py` and `.json` file under `src/`, `tests/`,
`schemas/` and `scripts/`, plus `pyproject.toml`, `MANIFEST.in`,
`README.md`, `docs/adr/*.md`, `docs/SCHEMA.md` and
`docs/LIMITATIONS.md`.

Covered files: 63. Freeze-tree files: 151.

## Packs

| Pack | Files | Bytes | SHA-256 |
|---|---:|---:|---|
| `reviews/REVIEW_PACK_01.md` | 13 | 72458 | `91e5e54720f1c6e0f122bf05471df88940556ab2a108a7ab9917cf4341db9734` |
| `reviews/REVIEW_PACK_02.md` | 13 | 62784 | `aff165b0e9a774f8883571eb2b1ca1cc8e3527ab370cff54f03c9c18eaed4246` |
| `reviews/REVIEW_PACK_03.md` | 13 | 57045 | `2e76edc683f5248331868855bcbc230a2297a98c393dcbac4a2110ca1b72368e` |
| `reviews/REVIEW_PACK_04.md` | 12 | 42434 | `4e7fdf467a14f50e11ac4233cd5791bb87ac2a4ec194c5d28e6e203e8c107dae` |
| `reviews/REVIEW_PACK_05.md` | 12 | 93977 | `a7a98af239520398df0b0796551aca3630fc767a87bee144968a9532e95ad93b` |

### REVIEW_PACK_01 contents

- `MANIFEST.in` — 292 bytes, SHA-256 `8f0499b497f738a89bdc0ea4048b2f277068799fb78438dfd903c3121271fc4e`
- `README.md` — 3787 bytes, SHA-256 `1252253c292cbe2d61941fa354e69dfb4d61089dc25cd925231faedb6c108efd`
- `docs/LIMITATIONS.md` — 1613 bytes, SHA-256 `d46a16c573d37c8c17a7ddf30fd4fd902ac87656209264bcea36fd770eee77e4`
- `docs/SCHEMA.md` — 10611 bytes, SHA-256 `a6c4d93e2c0b92b692c093cdcc6e20cff7dc4163111e9c9d792da7bb9b3c9b15`
- `docs/adr/ADR-001-fee-total-mismatch.md` — 1868 bytes, SHA-256 `cf85f55412677ec7cd485fe4e1723a54aabf329fc9ed9d3e0d628dd0c3bd17a6`
- `docs/adr/ADR-002-none-policy-coverage.md` — 1547 bytes, SHA-256 `95fe3e7822d0d15dfb8dbde84acd62d4815acc7cc5f552aaecafa32ae5044d24`
- `docs/adr/ADR-003-report-wire-additions.md` — 8406 bytes, SHA-256 `53f0eaf017f8e2cf41f04533a44034456ccad4e81dafe0127a7472d168909f4e`
- `docs/adr/ADR-004-programmatic-contract-parity.md` — 6468 bytes, SHA-256 `b74d739a53068342043d0667262514ecbb5c6674ccb82a05e2b3c869c5f9cdb1`
- `pyproject.toml` — 813 bytes, SHA-256 `f6ec3505697a9164a91c2538a6b4329ad1f5bad542fcc1db8ac7669a53465861`
- `schemas/events-v1.schema.json` — 12347 bytes, SHA-256 `d7694b831d9905f902b69ed3fa19802500d6bc3137a7ac3b6ea3bd16309006fc`
- `schemas/report-v1.schema.json` — 15111 bytes, SHA-256 `c114d11e3a81e84efcf19024e75ff72f637559599180f0cf6df620facffb10bc`
- `scripts/generate_fixtures.py` — 4721 bytes, SHA-256 `632a52f636d15a5b34f88c63b76a73a1fe0aa6a2878147a2d22ac270aed7df1e`
- `scripts/generate_notices.py` — 2487 bytes, SHA-256 `24e549513c28da6478330d0a4cd8c5feee63ae1861f47fdf042de6e7492329cc`

### REVIEW_PACK_02 contents

- `scripts/verify_release.py` — 9021 bytes, SHA-256 `d63ea88e26da2f84bb3e19b10d27f85e44322df85cb85aa7bb9d3755ffee5857`
- `scripts/verify_s0.py` — 16881 bytes, SHA-256 `83ab63077d5dd04152814bf9c6af828219ead0a7267ca65c8ffe7ed1ce3007f3`
- `src/cashinvariant/__init__.py` — 725 bytes, SHA-256 `d0ec3b301feb41a58d8c12bdca8a8f82ff2ce008aff5307f2a50b42c59e4b428`
- `src/cashinvariant/__main__.py` — 142 bytes, SHA-256 `d8276f3f0432800f8ee8a455c2215664d05d8f7cee2bcb94ad478f4484c610a2`
- `src/cashinvariant/cli.py` — 3070 bytes, SHA-256 `89bcb05764fcd5517d7201841f6acde4e8211e9eff8d9b1791b3af025f8b8f5b`
- `src/cashinvariant/diagnostics.py` — 16540 bytes, SHA-256 `4c73f8661c273477b707b69e4e58f0898de3f9e8c897dc88d1b86c27fa0fa769`
- `src/cashinvariant/export.py` — 7320 bytes, SHA-256 `5cb63d9c359ebfbcce7243474dd08838b37795142bbfea8933e134466a271ecb`
- `src/cashinvariant/fixtures/CI-A-valid-buy.json` — 921 bytes, SHA-256 `c11f3f0593f375cfccb1f3e4bba0f2aeef1befacf2793ad6e0fbda70df61e441`
- `src/cashinvariant/fixtures/CI-B-partial-fills.json` — 1285 bytes, SHA-256 `1ad3f0b18202917e1248518c11e00580bae549276845d576ac3c302ba009a3b4`
- `src/cashinvariant/fixtures/CI-C-buy-then-sell.json` — 1434 bytes, SHA-256 `404d4ab06af9e4617e45fd1d48251880e5cd3d27e0d93d5ae926d9c21dd6f5ec`
- `src/cashinvariant/fixtures/CI-D-deposit-withdraw.json` — 1072 bytes, SHA-256 `a354743b58d7d3cbcdea18466d2d8f6453918d73eab733f504104c41ac762d9e`
- `src/cashinvariant/fixtures/CI-E-rejected-order.json` — 668 bytes, SHA-256 `77642c9a6f63705d48ca9999169807cda0647b112475780f0039feae6a59ebe1`
- `src/cashinvariant/fixtures/CI-F-partial-then-cancel.json` — 1031 bytes, SHA-256 `fca09f5d5ca709f4d286507e498e8694a0a65023e2a8262f69a332119469fc02`

### REVIEW_PACK_03 contents

- `src/cashinvariant/fixtures/CI-G-cash-update-dropped.json` — 1312 bytes, SHA-256 `28e012be06d6addf06e48204d31c54e1ab0cde23ad1724a67341322db2ad0e70`
- `src/cashinvariant/fixtures/CI-H-fee-overdraft.json` — 1314 bytes, SHA-256 `67a0b441aa17d0a37f7b781dabd34d216663d3efdc2b36192f9be70a6d565343`
- `src/cashinvariant/fixtures/CI-I-overfill.json` — 1285 bytes, SHA-256 `e42994847bdd94d40ec64e4e8088bc983c7ecd0782fab17dd9776f198ec5c27d`
- `src/cashinvariant/fixtures/CI-J-oversell.json` — 946 bytes, SHA-256 `eea13a28261f52c83a7d4dea7488cc92cb932baccf2cadcc2ed9b2a2f62b0b92`
- `src/cashinvariant/fixtures/CI-K-duplicate-fee.json` — 1724 bytes, SHA-256 `22c0ad8f1d639ecfd79a127377cda69a9b8b53a43571492dc74c0598bb3a7d97`
- `src/cashinvariant/fixtures/CI-L-missing-snapshot.json` — 1084 bytes, SHA-256 `2dfb79c63406c2e524fbf881869776092134452ddb0da26bdc20c5cfeec1aebe`
- `src/cashinvariant/fixtures/CI-M-duplicate-event-id.json` — 734 bytes, SHA-256 `2ceda23aa70c701ac51966dace179bdc6829b1803e9a5fd1216a1e187ffa0394`
- `src/cashinvariant/fixtures/CI-N-unknown-event-type.json` — 634 bytes, SHA-256 `7d095cf401be37b955082e3e8636fecb7193c8dcc0c96e47f774c09a882ac20e`
- `src/cashinvariant/invariants.py` — 23137 bytes, SHA-256 `9c0a37e452558f8a077c3cfe2bdddb87f9797f2e6fa111c71b5a85c73a9342a1`
- `src/cashinvariant/io.py` — 5274 bytes, SHA-256 `c49aeabfc581c922084f8373a58901df466275799948b0f522fa293bbf14bb44`
- `src/cashinvariant/ledger.py` — 6031 bytes, SHA-256 `fbac19bdd6938e945047b78522664492ed13ca6f66dfe76a85b80b481f7741f4`
- `src/cashinvariant/report.py` — 2245 bytes, SHA-256 `9e86212f045119b8b2c92668d4e0ef8d7841a177c15f7db58153c25a729c3b6c`
- `src/cashinvariant/schema.py` — 8547 bytes, SHA-256 `17df0f9871d571776932677668fd207850c1c20de850803b56d6002a79e83d35`

### REVIEW_PACK_04 contents

- `src/cashinvariant/ui/__init__.py` — 32 bytes, SHA-256 `31bcb3bc7f277f13743650e4184ae154b66b56a651f154a5b6630558bb2bfdd8`
- `src/cashinvariant/ui/app.py` — 9553 bytes, SHA-256 `3fef0e7fa24e70e59c80a431fb670ea02484b9af561fc12422ef7d67f3038b8b`
- `src/cashinvariant/ui/charts.py` — 2868 bytes, SHA-256 `f5837fdc5cdfdb6feb7a805695b024541bb406b81f07c68e39e82e844437ea5f`
- `src/cashinvariant/ui/components.py` — 5193 bytes, SHA-256 `7805f2c0e891ca4904b057f050780d5cd5341a50fe3dcbd7079d8289875c5e99`
- `tests/e2e/test_acceptance.py` — 3147 bytes, SHA-256 `d424c2ded215c7f2311d2e99a4c5242c935be608d9c97bffc1f9e70657a7c3f3`
- `tests/e2e/test_ui_smoke.py` — 3072 bytes, SHA-256 `d8ae0cea3346de6111d47240af8dcb1a90cb2bdeb08ada2c2a025afb9ebbe26a`
- `tests/golden/test_fixtures.py` — 4276 bytes, SHA-256 `d4304aa0f3223d647babf417d7c68b4c3173273448888843a5c44c133ebd7816`
- `tests/mutation/__init__.py` — 0 bytes, SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- `tests/mutation/test_defect_detection.py` — 2756 bytes, SHA-256 `394026e12665187fb99d95e2e6d9e0830909a0c6c6c446ba9d238cc31726dd2a`
- `tests/oracle/reference_ledger.py` — 3353 bytes, SHA-256 `3d6fa162275ab8df370e486c5f5888056a015c5af12c39b60d656f4c2ae63912`
- `tests/property/__init__.py` — 0 bytes, SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- `tests/property/test_oracle_parity.py` — 5869 bytes, SHA-256 `fc27915da6f8d81f4ee0aac8be0156becd34e2d252d219b9dd801b81143fb241`

### REVIEW_PACK_05 contents

- `tests/test_cli.py` — 2907 bytes, SHA-256 `29df56c3d04d3b39c4945acc0c936484eb80d73b65eaa61fb97cb921793e3619`
- `tests/test_diagnostics.py` — 6316 bytes, SHA-256 `5a14d75db6658b2514e93334c72fd97f74fa448443b2e8197752829e0ece7920`
- `tests/test_export.py` — 3885 bytes, SHA-256 `50135e9d7d7ebb5cc7eddec77ecb4829507f4be89cdd1face3af3de99fcb8348`
- `tests/test_fix_p052_08.py` — 5752 bytes, SHA-256 `18754bf5890555931b4471452516951514af333d1e6a24f32eafa4baf693462b`
- `tests/test_invariants.py` — 6075 bytes, SHA-256 `fd6b8915fbbdab2f7dcd31b666a6e4b2ac04dcc62b868b4519d5703a59f76b85`
- `tests/test_io.py` — 4740 bytes, SHA-256 `27ad254187e477fca6c98c00d9f783a79382ea8d22fe329c94d33e2090b64f00`
- `tests/test_ledger.py` — 3769 bytes, SHA-256 `9be6d666911de1094036e413329978c7adc6c0b9285a435d6ccb011362b99409`
- `tests/test_oracle_contract.py` — 7091 bytes, SHA-256 `c4101da077a338152f3e6aa349019f440111510357198fd96c5e09d8af2d2b0a`
- `tests/test_r1_fixes.py` — 7506 bytes, SHA-256 `42d5e910d443aecd1b84cd65ca86a2b54fb51ad87ae9122a6c55c7ca7663a014`
- `tests/test_r2_fixes.py` — 11852 bytes, SHA-256 `5e6294a61643a329615589126ff799db69babad38f467f14aebedfc2179aa38e`
- `tests/test_review_fixes.py` — 24937 bytes, SHA-256 `28faa3eb5130450eaccce49fb4460d59c192925c2190a756c0e748bffc463e1f`
- `tests/test_schema.py` — 7022 bytes, SHA-256 `60a327244322470ec63c474b8a23bbc75112c72fe231ff116804514748d627a6`
