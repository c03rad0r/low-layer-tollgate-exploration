# R1 bounded saved-source import — 2026-12-29

Operator: OpenCode agent, offline workstation only. Nodes: none. FIPS version/rev:
not involved. TollGate external revision: not involved. Repository base:
`7e41237dbc14d5c12c82a96a834972257ea58378`, canonical c03rad0r master.
Original checkout `162ebfd` and other worktrees preserved. No collection/traffic,
fleet, labgrid, payment, FIPS or deployment operations. Physical VT-01/02/03 NOT RUN.

## Raw command output first

Tests were written before importer implementation. Initial command:
`PYTHONPATH=experiments/virtual-transports python -m pytest experiments/virtual-transports/tests/test_raw_import.py -q`
exited 2 during collection: `ModuleNotFoundError: No module named 'raw_to_capture'`.

Final relevant suite:
```
$ PYTHONPATH=experiments/virtual-transports python -m coverage run --branch --source=experiments/virtual-transports -m pytest experiments/virtual-transports/tests -q
........................................................................ [ 48%]
........................................................................ [ 97%]
....                                                                     [100%]
148 passed in 7.84s
$ python -m coverage report -m --include='*/raw_to_capture.py,*/capture_to_evidence.py,*/bond_doctor.py,*/build_fixtures.py' --fail-under=100
Name                                                    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------------------------------------------------------
experiments/virtual-transports/bond_doctor.py             142      0     50      0   100%
experiments/virtual-transports/build_fixtures.py           40      0      4      0   100%
experiments/virtual-transports/capture_to_evidence.py     106      0     52      0   100%
experiments/virtual-transports/raw_to_capture.py           94      0     32      0   100%
---------------------------------------------------------------------------------------------------
TOTAL                                                     382      0    138      0   100%
$ PYTHONPATH=sidecar python -m pytest sidecar/tests -q
..................................................................... [ 35%]
.............................................................................................................................         [100%]
194 passed, 14 subtests passed in 2.47s
```

An earlier incorrectly configured `python -m unittest discover -s sidecar/tests -v`
exited 1: `Ran 16 tests in 0.001s`, `FAILED (errors=16)`; each import failed with
`ModuleNotFoundError: No module named 'tollgate_fips'`. Correct PYTHONPATH suite above
passed. No sidecar code changed. Automated review-agent launch failed:
`Model unavailable: anthropic/claude-sonnet-4-20250514`; not a review approval.

## Interpretation and limits

R1 supports only pinned iproute2 6.1.0 route-get JSON and iperf 3.12 client TCP,
single stream, no omitted warm-up/bidir. Source semantics checked against pinned
upstream code linked in raw-import-runbook.md; public sample is authored synthetic,
not captured output. Exactly bounded source texts carried in a manifest identifying
versions, commands, declared socket/direction/window and clock, with envelope
SHA-256 hashes for embedded UTF-8 output and bundle bytes. No external includes.

Socket negotiation/fallback, flow identity/useful counters and device mappings are
NOT derived from ss or route/iperf fields: independent normalized observations are
required. Unknown required socket facts produce incomplete; null per-flow counters
remain null for capture translator. Iperf delivery is independent receiver bytes,
not per-leg allocation. Loaded p95 RTT always unknown. Normalized does not imply
complete evidence, doctor acceptance, paid service or resilience. Synthetic active,
idle/reset/reverse cases and CLI raw -> normalized -> evidence -> doctor are tested.
Unsupported formats/malformed/oversize/nonfinite/duplicates, ambiguous routes and
receiver summaries, stale and directional mismatches are tested. Exact alignment
is required; no timestamp correlation or duration rounding is guessed.

Human review/check gates remain required before landing. Local coverage is not CI,
review approval or merge evidence. PR #9 is OPEN; GitHub reported `CLEAN`, empty
reviews/reviewDecision/reviewRequests/statusCheckRollup at submission. Exact blocker:
no independent human approval and no recorded check runs; CLEAN is not authorization
to merge. No self-approval/bypass attempted. Canonical ls-remote still reports master
`7e41237dbc14d5c12c82a96a834972257ea58378`, not this branch. **Not landed**.
PR: https://github.com/c03rad0r/low-layer-tollgate-exploration/pull/9
