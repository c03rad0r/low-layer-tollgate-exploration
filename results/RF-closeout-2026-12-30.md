# RF/VT finite offline closeout — 2026-12-30

Operator OpenCode; local synthetic files only; nodes none; FIPS version/rev N/A.
Canonical base `9b5aef3982cc7d730db254ceed0952a56d5501ec` verified by
`git ls-remote origin refs/heads/master`. Original checkout remains clean at
fork-only `162ebfd9a1aeac95155ff878568ed269994e26ec`; all previous worktrees preserved.
Physical RF/VT **NOT RUN**. No live mint/payment/radio/hardware/fleet/deployment,
FIPS changes, private patches or CRM material published.

## Raw commands and results before interpretation

```text
$ PYTHONPATH=sidecar:experiments/radio:experiments/virtual-transports COVERAGE_FILE=/var/tmp/build/c08rad0r/opencode/rf-final.coverage python -m coverage run --branch --source=experiments/radio,experiments/virtual-transports -m pytest -q sidecar/tests experiments/radio/tests experiments/virtual-transports/tests
526 passed, 14 subtests passed in 10.27s
$ COVERAGE_FILE=/var/tmp/build/c08rad0r/opencode/rf-final.coverage python -m coverage report --omit='*/tests/*'
TOTAL production 1115 statements 0 missed 456 branches 0 partial 100%
```

This first combined run was on canonical PR #19 merge. Final scope review found
logical-frame tariff should debit on accepted frame, not first TX. Added
preimplementation assertion: `PYTHONPATH=experiments/radio python -m pytest -q experiments/radio/tests/test_credit.py`
reported 1 failed, 20 passed (expected charged 2, actual 0). Corrected debit to
acceptance and retained missed-service refund; all retry/TX charges remain zero
for logical tariff. First combined fix run: 1 failed, 525 passed +14 subtests,
a prior conflict test expected pre-acceptance debit semantics. Updated that test
to assert accepted charge 2 then explicit cancellation refund 0.

```text
$ PYTHONPATH=sidecar:experiments/radio:experiments/virtual-transports COVERAGE_FILE=/var/tmp/build/c08rad0r/opencode/rf-final.coverage python -m coverage run --branch --source=experiments/radio,experiments/virtual-transports -m pytest -q sidecar/tests experiments/radio/tests experiments/virtual-transports/tests
526 passed, 14 subtests passed in 8.84s
$ COVERAGE_FILE=/var/tmp/build/c08rad0r/opencode/rf-final.coverage python -m coverage report --omit='*/tests/*'
credit.py 139/139 statements, 58/58 branches
feasibility.py 36/36, 14/14
policy.py 59/59, 26/26
postage.py 84/84, 36/36
serialize_sizes.py 11/11, 2/2
upstream.py 63/63, 32/32
existing VT modules 725/725, 288/288
TOTAL production 1117/1117 statements, 456/456 branches; 100% each
```

All new/changed radio logic **392/392 lines, 168/168 branch destinations**.
No exclusions; production-only display omits tests, instrumentation includes them.
Sidecar executable logic unchanged; all 194 tests +14 subtests included. Local
coverage is not independent review/CI or hardware success.

## Normal PR landings

| PR | Head commit | Canonical merge |
|---|---|---|
| #15 RF0 | `83e4ad4` | `eced1ab3cab1533a9350013159e9ab2e6296d496` |
| #16 RF1 | `42bcf8e` | `fdd9bd63305b9f0f3a9c79488ee5d0aa2eca0bd6` |
| #17 RF2 | `e66fad2` | `f32daf57e3647c10618961a7f5ce061b0e80a51e` |
| #18 RF3 | `9f72a31` | `2a16c39457285b51487d81ff151245c59426e9ff` |
| #19 VT-04 | `81e9d7b` | `9b5aef3982cc7d730db254ceed0952a56d5501ec` |

Each predecessor acceptance rerun in next canonical-based clean worktree before
interpretation; full combined run above verifies last merge. `gh pr merge --merge`
normal gates only; no admin bypass, self-approval or direct default push. Observed
required approvals 0, conversation resolution required, no status checks/reviews
recorded; do not claim independent approval/CI. Final corrective closeout PR
requires the same normal gates and a final remote-default acceptance rerun.

## Finite completion and exact deferred gates

RF0 offline classification complete: legacy locked-token shape 521 B binary
exceeds proposed 255 cap before outer bytes; actual B0/B2/fragmented profiles
INSUFFICIENT. Need selected established authenticated outer encoding, verified
PHY boundary/firmware, complete interoperable vectors and measured resources/
airtime. BLS profile not substituted; no invented savings.
RF1–RF3 complete only their justified bounded abstract accounting/quote subsets.
Trusted labels and whole-transition checkpoints are not authentication/durable
power-loss proof. Need actual matched gate/service, liability backing, recovery/
closure/key lifecycle, observed counters/costs, settlement batches/HTTPS and
physical faults before empirical RF claims, longer chains or steering. Fixed
policy retained; RF3b blocked by VT-01 directional subflow progress.
VT-04 synthetic acceptance/refund/replay completed separately; actual condition
must be enforced by an established settlement mechanism, not this oracle.
VT-01/02/03 physical evidence, VT-05 independent alternates and VT-06 measured
capacity calibration remain blocked. P/Q/R/S not redone. Existing AP/BLE/Tor,
actual handler settlement, on-device flash/power-loss and operational gates
remain open. No unblocked finite empirical gate remains; no fake bench substitutes.
