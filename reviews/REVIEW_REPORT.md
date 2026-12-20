# T014 independent review of CashInvariant

**Hold S4.** I reviewed commit `c651c8027a9f22d768c05cd808706d895d3eb940` independently of the implementation. **0 P0, 5 P1, 3 P2, 1 P3.** The reference cash arithmetic and #5047 diagnosis held. The validator can still certify an overfilled order, ambiguous transactions, unobserved activity or inconsistent fee evidence. The T014 exit condition remains unmet despite a green suite.

Book refers to the frozen PROJECT_BOOK, Plan to IMPLEMENTATION_PLAN. Module paths are relative to src/cashinvariant. Severity follows Plan §11. I classified lifecycle, strict input, fee and coverage failures as P1. I found no incorrect trade formula or missed #5047 cash deduction. Per Plan §4 T014, open FIX tasks and repeat independent review after repairs. Plan §11 requires an ADR and synchronized specifications before changing contract or status semantics.

## P1 findings

1. **Repeated acceptance erases fills.** Book §6 FR-03/04, §§7.2, 7.6 INV-02/03. In probe `reset`, o1 accepts 2, fills 1, accepts the same terms again and fills 2. Both snapshots reconcile. The CLI returns PASS/0 for 3 filled against 2. ledger.py:117–119,134–138 replaces the order and starts filled quantity at zero. invariants.py:173–191 also drops prior witness IDs. This bypasses the partial-fill limit. Reject repeated acceptance for the same identity before replacing state and exercise terminal-state reuse too.
2. **Duplicate transaction identities pass.** Book §6 FR-01/07/08, §7.2 and Plan §4 T003. Probes `duplicate` and `adjustment` both return PASS/0 instead of INVALID_INPUT/2. io.py:88–99 checks event IDs only. ledger.py:140–146 overwrites the fill lookup or applies another adjustment, and invariants.py:193–202 links subsequent fees to the latest fill. This leaves a fee reference ambiguous and permits duplicate cash movement identities. Enforce uniqueness separately for fill and adjustment definitions. Preserve repeated references and CI-K's specific duplicate fee FAIL rule. INV-01 explicitly names event IDs, so this finding relies on FR-01's broader duplicate ID requirement.
3. **A contradictory fee observation receives PASS.** Book §6 FR-09/11, §§7.6–7.7. Probe `fees` reports expected 0, observed 1 at e3, causal IDs [e2], yet exits 0. diagnostics.py:46–53 records the difference. invariants.py:203–213 only compares cash and positions and diagnostics.py:128–136 ignores the mismatch when setting status. tests/test_diagnostics.py:50–58 checks values without asserting status. Automation trusting PASS misses a supplied fee discrepancy. Adopt a nonpassing disposition and regression assertion. The ten invariants do not explicitly assign a fee-total mismatch code. Resolve that mapping by ADR without assuming a fee event was missing.
4. **An opening snapshot alone can certify a later trade.** Book §2, §6 FR-10, §§7.6–7.7 INV-10 and §14. Probe `none` returns PASS/0 with no balance observation after the buy. schema.py:20 and invariants.py:117–143 accept any snapshot for policy none. An opening observation cannot distinguish a successful debit from a dropped one. I interpret insufficient evidence under §7.7 as INCOMPLETE/3. The Book does not define none in detail. Specify its minimum evidence and require coverage through the last financial event before granting PASS.
5. **Accepted exponent can prevent any report.** Book §§7.3, 7.7, 13, Plan §4 T003/T010. Probe `bounds` sets CI-A currency_exponent to 5000. schema.py:52 and schemas/events-v1.schema.json:22–26 impose only a minimum. ledger.py:71–77 produces a large integer. report.py:35–39 raises ValueError at the Python 4300-digit conversion limit via cli.py:58. Exit 1 with a traceback and no report is indistinguishable by code from an audited FAIL. Define supported numeric bounds including derived totals and return a structured rejection for unsupported values, or support the full accepted range.

## P2 findings

1. **Derived evidence loses its qualification.** Book §7.2. Probe `derived` yields matching engine_calculated evidence. Neither JSON nor HTML identifies it or warns that it provides no independent confirmation. diagnostics.py:32–35,49–53 retains provenance in trace or mismatch only, report.py:35–39 strips trace, and export.py:144–163 omits the warning. Balances and status remain correct, but readers lose evidence context. Add a visible qualification to UI and HTML and agree a wire representation through the schema process.
2. **JSON omits invariant details.** Book §9.2 E and §13, Plan §4 T010. Inspect CI-G JSON versus its HTML matrix. report.py:27–39 excludes invariant_results, which schemas/report-v1.schema.json:394,493–525 cannot accept. Consumers get the first witnesses only. This is a gap between the UI export requirement and frozen schema, with no observed model drift. Reconcile the requirements by ADR before extending v1.
3. **Timeline and matrix omit requested detail.** Book §9.2 A–C, FR-13. Inspect CI-G HTML and ui/components.py:58–77. The matrix has first sequence but no trigger counts. Timeline rows omit fill economics, position changes and fee linkage. ui/app.py:53–70 provides partial recovery by event inspection. The fixture selector at ui/app.py:132–134 also lacks a rebate example (CI-H and K contain positive fees only). Track as presentation follow-up. Supply counts and event details from core trace and add a rebate demo without duplicating replay.

## P3 finding

1. **Dependency notice scope needs clarification.** Book §11, Plan §4 T015. Compare `grep -c '==' requirements.lock` (47 pins, lines 6–52) with THIRD_PARTY_NOTICES.md:3–17 (six direct entries). The file explicitly limits itself to direct packages. Project MIT identity is consistent. Document whether the inventory covers transitives and include the remaining license metadata if the Book's inventory covers the full lock. No legal compliance conclusion is implied.

## Verification at the reviewed commit

- `.venv/bin/python -m pytest -q` returned 0, 182 passed in 21.17 s.
- `.venv/bin/python -m pytest -q tests/property tests/mutation --hypothesis-show-statistics` returned 0, 7 passed in 11.91 s. Hypothesis produced 1,000 passing parity cases and 1,000 passing missing-snapshot cases, zero failures. It discarded 87 and 89 draws respectively. These meet Book §12 and Plan §7.2. Both settings are deterministic. Five of five targeted input mutations detected. The generators use unique identities, matching fee observations and two positive coverage policies. They do not exercise the P1 counterexamples.
- `.venv/bin/python -m pip check` returned 0. All 47 installed versions matched the local lock. Both full schemas passed Draft 2020-12 schema checks and matched Pydantic generation except for the explicit dialect declaration.
- The suite includes AppTest upload, four states, witness inspection, actual download retrieval and a socket/DNS interception test (tests/e2e/test_ui_smoke.py:19–78, test_acceptance.py:18–85). No live browser or network used. Performance was not independently timed. Historical evidence/T013_ACCEPTANCE.md:12–27 reports preloaded validation median/P95 of 0.179/0.188 s at 10k and 2.940/3.786 s at 100k, within Plan §7.3. Those timings exclude loading.

### CLI and #5047

From the repository root, substitute A, G, L or M for the fixture letter.

```bash
out=$(mktemp -d)
for c in A G L M; do
  .venv/bin/python -m cashinvariant audit examples/fixtures/CI-"$c"-*.json --report "$out/$c.json" --html "$out/$c.html"
  echo "$c $?"
done
```

| Fixture | Status | Exit | Evidence |
|---|---|---:|---|
| A | PASS | 0 | 9783 minor, ABC 2 |
| G | FAIL | 1 | INV-06 at e4, first observed mismatch at e5 |
| L | INCOMPLETE | 3 | SNAPSHOT_COVERAGE_GAP |
| M | INVALID_INPUT | 2 | DUPLICATE_EVENT_ID |

Each JSON matched a second run without HTML byte for byte. All four raw SHA-256 values matched the input bytes, including M. All emitted probe and fixture reports validated against report-v1. HTML scans found no HTTP(S) URLs, src or href attributes. The CSP uses an http-equiv meta attribute.

Book §§8.1–8.2, 13 and tests/golden/test_fixtures.py:77–103 agree with CI-G. Opening 25000100 less 2500000 leaves 22500100. The second debit 22502250 leaves −2150 USD minor units. Related events are e1, e2, e4. At e5 observed 22500100 minus expected −2150 gives +22502250. Both positions are ABC 2500. Only e4 (fill f2) falls after the matching e3 snapshot.

### Probe reproductions

Run this local Python block from the root. It uses fresh copies and prints each exit and payload. The five P1 findings and derived evidence case above give actual versus expected behavior. Additional controls below matched the contract.

| Probe | Observed | Book clause |
|---|---|---|
| early, fx | FAIL/1 INV-08 for a fee before f1 and a EUR fee against USD | §7.6 |
| extra | FAIL/1 INV-05, XYZ 1 at e3, causal e2 | §7.6 |
| gap | PASS/0 with sequence 1,2,9 | FR-02 |
| partial, middle | INCOMPLETE/3 for false completeness or missing intermediate snapshot | FR-10 |
| even, up | PASS/0, 1 × 1.005 debits 100 or 101, leaving 10283 or 10282 | §7.3 |
| sell | PASS/0, opening ABC 2 sold to zero, 10983 minor | §7.4 |
| float | INVALID_INPUT/2 INVALID_NUMBER for price token 3.0 | FR-01, §7.3 |

```bash
.venv/bin/python - <<'PY'
import json, sys, subprocess, tempfile
from pathlib import Path
def fixture(c):
    return next(Path('examples/fixtures').glob('CI-'+c+'-*'))
with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)/'input.json'
  for name in 'fees derived extra gap partial even up sell early fx float duplicate reset middle none adjustment bounds'.split():
   d=json.loads(fixture('B' if name in ['duplicate','reset','middle'] else 'D' if name=='adjustment' else 'A').read_bytes())
   e=d['events'];o,f,t=e[:3];a=d['account']
   fee=dict(seq=0,event_id='fee',type='FEE',fee_id='q',fill_id='f1',amount_minor=1,currency='USD')
   if name=='fees':t['fees_total_minor']=1
   if name=='derived':t['source_kind']='engine_calculated'
   if name=='extra':t['positions']['XYZ']='1'
   if name=='gap':t['seq']=9
   if name=='partial':d['coverage']['complete']=False
   if name in ['even','up']:
    o['qty']=f['qty']=t['positions']['ABC']='1';f['price']='1.005';t['cash_minor']=10283
    if name=='up':a['rounding']='ROUND_HALF_UP';t['cash_minor']-=1
   if name=='sell':o['side']='SELL';a['opening_positions']={'ABC':'2'};t.update(positions={},cash_minor=10983)
   if name=='early':e.insert(0,fee);t['cash_minor']-=1;d['coverage']['snapshot_policy']='end_of_stream'
   if name=='fx':fee.update(seq=4,currency='EUR');e.extend([fee,dict(t,seq=5,event_id='end',cash_minor=9782)])
   if name=='float':f['price']=3.0
   if name=='duplicate':e[3]['fill_id']='f1'
   if name=='reset':
    o['qty']='2';e.insert(3,dict(o,event_id='again'))
    for i,x in enumerate(e,1):x['seq']=i
   if name=='middle':e.pop(2)
   if name=='none':d['coverage']['snapshot_policy']='none';e.insert(0,dict(t,seq=0,event_id='start',cash_minor=10383,positions={}));e.pop()

   if name=='adjustment':t['adjustment_id']=o['adjustment_id']
   if name=='bounds':a['currency_exponent']=5000
   p.write_text(json.dumps(d))
   r=p.with_name(name+'.json')
   run=subprocess.run([sys.executable,'-m','cashinvariant','audit',p,'--report',r,
                       '--html',p.with_suffix('.html')] if name=='derived' else
                      [sys.executable,'-m','cashinvariant','audit',p,'--report',r],capture_output=True)
   print(name,run.returncode,r.read_text() if r.exists() else run.stderr.decode().splitlines()[-1])
   if name=='derived':print('Source visible:', 'engine_calculated' in p.with_suffix('.html').read_text())
PY
```

## Coverage by Plan §10.1

| Book / Plan | Implementation and assessment |
|---|---|
| §6 FR-01/02, §§7.1–2, 7.6 INV-01, §11 | schema.py:8–22,42–132 and schemas/events-v1.schema.json:4–60,448–515 enforce strict models, eight tags and closed objects. io.py:13–14,28–119 bounds bytes and events, rejects float tokens, duplicate keys, event IDs and nonincreasing sequences. invariants.py:65–82 rechecks model streams. diagnostics.py:82–89 rejects negative openings. See P1 items 2 and 5. |
| FR-03/04, INV-02/03 | ledger.py:113–141 and invariants.py:173–193 check references, terminal states and strictly greater cumulative quantity. Equality succeeds. Missing terms truncate trusted trace and yield INVALID_INPUT at diagnostics.py:96–121. See P1 item 1. |
| FR-05/06/08, §§7.3–4, INV-06/07 | ledger.py:71–111,123–155 uses exact Decimal products, one rounding per fill, integer signed cash, exact quantity fallback and signed adjustments in supplied order. No snapshot write path. invariants.py:215–225 checks negative cash after changes and negative inventory on position changes. Zero is allowed. Wire rounding is explicitly required per docs/SCHEMA.md:19 and Book §14. |
| FR-07, INV-08/09, §7.5 | ledger.py:142–146 subtracts charges and credits rebates. invariants.py:194–202 checks prior fill, fee identity and currency. Lines 85–102,227–231 reverse negative postings and compare both legs. Equal legs are constructed together, limiting independent detection. tests/test_invariants.py:104–112 injects imbalance. |
| FR-09, INV-04/05 | invariants.py:109–114,203–213 compares exact cash and nonzero position maps including unexpected instruments. diagnostics.py:32–55 compares optional fees. See P1 item 3. |
| FR-10, INV-10, §7.7 | invariants.py:117–143,233–242 tracks partial declaration, absence, intervening financial activity and final snapshot policy. diagnostics.py:115–136 prioritizes unsafe replay, then violations, then incomplete evidence. See P1 item 4. |
| FR-11, §§7.7, 8.1–2, 13 | diagnostics.py:25–55,107–113 selects minimum sequence then invariant ID independently of first mismatch. Matching snapshots reset economic IDs. CI-G verifies both anchors. |
| FR-12, §§7.7, 13 | io.py:39–49 hashes raw bytes within the limit. diagnostics.py:64–70 falls back to canonical bytes for directly built models without raw input. cli.py:15,41–75 maps statuses, handles loader errors and stages writes. report.py:35–39 sorts keys and validates wire fields. schema.py:174–211 and schemas/report-v1.schema.json:394–459 enforce reason codes. See P2 items 1–2. |
| FR-13, §§9–11 | ui/app.py:20–29,73–149 uses the single validator. ui/components.py:8–55 formats signed integer digits and derives display deltas only. Green PASS, amber INCOMPLETE, red FAIL and INVALID_INPUT. ui/charts.py:17–64 reads trace values. export.py:47–98,134–165 draws inline SVG with floating-point screen coordinates only. No float ledger path. .streamlit/config.toml:1–8 disables usage statistics and binds loopback. See P2 item 3. |
| §12, Plan §§4 T004, 7.2 | tests/oracle/reference_ledger.py:3–4,15–80 imports only dataclasses and decimal, replays dictionaries and scales via tuple exponent. Quantity precision logic resembles production, so parity alone cannot exclude common errors. tests/property/test_oracle_parity.py:99–140 compares each prefix including cumulative fills and separately removes required snapshots. tests/mutation/test_defect_detection.py:32–84 covers stale cash, stale position, duplicate fee, overfill and oversell. |
| §8.3, Plan §7.1 | tests/golden/test_fixtures.py:16–103 and examples/fixtures/CI-A through CI-N cover 14/14. A buy, B partial, C round trip, D funding, E reject and F cancel pass. G dropped debit, H fee overdraft, I overfill, J oversell and K duplicate fee fail. L missing snapshot is incomplete. M duplicate event and N unknown tag are invalid. |
| §§10.1, 11, Plan §4 T015 | pyproject.toml:5–28, requirements.lock:6–52, LICENSE:1–21 and THIRD_PARTY_NOTICES.md:7–17 agree on MIT project identity and direct dependency names and versions within declared ranges. See P3 for inventory scope. |
