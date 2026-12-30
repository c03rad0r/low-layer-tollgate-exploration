# RF1 matched synthetic correction — 2026-12-30

Operator OpenCode; local files only; nodes none; FIPS version/rev N/A.
TollGate canonical base `fdf07b5`; isolated worktree
`/var/tmp/build/c08rad0r/opencode/low-layer-rf1-matched`, branch
`rf1-matched-correction`. Original checkout and fork-only `162ebfd` untouched;
all previous worktrees preserved. No hardware/fleet/payment/FIPS/deployment work.

## Raw commands and results before interpretation

Test contract written before `matched.py` existed:

```text
$ PYTHONPATH=experiments/radio python -m pytest -q experiments/radio/tests/test_matched.py
ModuleNotFoundError: No module named 'matched'
1 error in 0.30s (exit 2)
```

After implementation and full snapshot comparison at every suffix transition:

```text
$ PYTHONPATH=sidecar:experiments/radio:experiments/virtual-transports COVERAGE_FILE=/var/tmp/build/c08rad0r/opencode/rf1-matched-full.coverage python -m coverage run --branch --source=experiments/radio,experiments/virtual-transports -m pytest -q sidecar/tests experiments/radio/tests experiments/virtual-transports/tests
529 passed, 14 subtests passed in 11.43s
$ COVERAGE_FILE=/var/tmp/build/c08rad0r/opencode/rf1-matched-full.coverage python -m coverage report --omit='*/tests/*'
matched.py 83 statements, 0 missed, 38 branches, 0 partial, 100%
credit.py 139 statements, 0 missed, 58 branches, 0 partial, 100%
TOTAL production 1200 statements, 0 missed, 494 branches, 0 partial, 100%
$ python experiments/radio/matched.py > /var/tmp/build/c08rad0r/opencode/rf1-matched-replay.json
exit 0; JSON contains complete 24-event schedule and 24 reports/outcomes per arm
```

Exact final numeric output (columns reordered from JSON for readability):

| arm | purchased | settled | outstanding | credit | charged | refunds | reserved_added | released | reserved | TX | received B | drops | checkpoints | suffix comparisons |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| unpaid | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6 | 96 | 3 | 0 | 0 |
| logical | 200 | 200 | 0 | 196 | 4 | 6 | 0 | 0 | 0 | 6 | 96 | 3 | 24 | 276 |
| attempt | 200 | 200 | 0 | 188 | 12 | 0 | 24 | 12 | 0 | 6 | 96 | 3 | 24 | 276 |
| airtime | 200 | 200 | 0 | 140 | 60 | 0 | 120 | 60 | 0 | 6 | 96 | 3 | 24 | 276 |

New logic **83/83 executable lines and 38/38 branch destinations**, no exclusions.
Combined RF/VT **1200/1200 and 494/494**. Production-only display omits tests,
not executable implementation. All 194 existing sidecar tests +14 subtests are
included in full regression. These are local results, not independent review/CI.
An attempted review subagent could not start (configured model unavailable);
no independent review is claimed.

## Corrective interpretation (not replacement of historical evidence)

[Original RF1](RF1-2026-12-30.md) and [historical closeout](RF-closeout-2026-12-30.md)
remain unchanged. Their finite-completion language was too broad: the unpaid
control was prose, tariffs did not all execute one identical schedule, and the
explicit every-transition restart test covered only attempt tariff.

`matched.py` now executes a separate no-finance queue control and reuses
`credit.Model` for logical/attempt/airtime. One immutable authored schedule
covers successful retry, partial spend-ceiling release, two TX with no receipt,
deadline expiry before TX, inclusive deadline TX and retry-cap refusal,
duplicate purchase/admission/completion and pending/confirmed/duplicate mock
settlement. Purchase/settlement slots are inert in unpaid control: it has no
grants, reservations, debits or settlement. All five admissions are funded in
paid arms to avoid changing the traffic schedule; existing model tests retain
unpaid refusal/exhaustion coverage. This is not a general trace-input API.

Each arm emits every event/outcome/report. TX, received bytes and drops match
control after every slot; both reconciliation identities are checked at every
slot. Cumulative reservations and unused releases distinguish actual consumption
from refunded logical service. Logical acceptance charges 10 gross across five
frames, refunds 6 on three missed services, leaving 4 net. Attempt consumes
6 x 2 = 12; airtime consumes 6 x 10 = 60 arbitrary units. No measured airtime.

All 24 committed event boundaries (including idempotent no-ops) are copied and
restored for each paid tariff. Each restored suffix compares outcomes, reports
and full trusted model snapshots after every later event against uninterrupted
execution: 24 checkpoints and 276 suffix comparisons per tariff, 72 and 828
across paid arms. This is neither disk persistence nor inside-transition crash
recovery. Tests assert independent expected totals, identities, determinism and
CLI/module entrypoints. Coverage is not evidence that every possible schedule
or Model transition has been explored.

Actual established authenticated outer profile, real device/PHY/airtime/resource
measurements, rate-limited top-up lane, durable recovery/key lifecycle, real
settlement and physical comparisons remain blocked/NOT RUN. No speed, service
eligibility, live mint, wire-format or new milestone claim follows.

## Landing

Normal PR landing and canonical verification are reported by the executing
session with exact PR/head/merge SHA. No self-approval, admin bypass or direct
default push is authorized. This record captures pre-landing evidence only.
