# VT offline preparation — 2026-12-29

Operator: OpenCode implementation agent. Nodes: local host only; no fleet nodes.
FIPS version/rev: not executed. TollGate/source baseline:
`92a1329a508525e67ee3591726754eb6875daf76` (canonical origin/master).
No hardware experiment, funds, mint, deployment or network collector was run.

## Raw command results before interpretation

```text
$ git ls-remote --symref origin HEAD
ref: refs/heads/master HEAD
92a1329a508525e67ee3591726754eb6875daf76 HEAD
$ git fetch origin master
From https://github.com/c03rad0r/low-layer-tollgate-exploration
 * branch master -> FETCH_HEAD
$ git worktree add -b vt-offline-evidence /var/tmp/build/c08rad0r/opencode/low-layer-vt-offline origin/master
branch 'vt-offline-evidence' set up to track 'origin/master'.
HEAD is now at 92a1329 Merge master after the relay integration
$ python -m pytest experiments/virtual-transports/tests -q
ERROR collecting test_doctor.py: ModuleNotFoundError: No module named 'bond_doctor'
1 error (tests first, before implementation)
$ python experiments/virtual-transports/build_fixtures.py
(exit 0)
$ PYTHONPATH=experiments/virtual-transports python -m coverage run --branch --source=experiments/virtual-transports --omit='*/tests/*' -m pytest experiments/virtual-transports/tests -q
64 passed in 2.42s
$ python -m coverage report -m --fail-under=100
Name                                               Stmts   Miss Branch BrPart  Cover
experiments/virtual-transports/bond_doctor.py        142      0     50      0   100%
experiments/virtual-transports/build_fixtures.py      40      0      4      0   100%
TOTAL                                                182      0     54      0   100%
$ (cd sidecar && python -m pytest -q)
194 passed, 14 subtests passed in 1.90s
$ git diff --check
(exit 0)
$ gh repo view c03rad0r/low-layer-tollgate-exploration --json defaultBranchRef,nameWithOwner
{"defaultBranchRef":{"name":"master"},"nameWithOwner":"c03rad0r/low-layer-tollgate-exploration"}
$ gh api repos/c03rad0r/low-layer-tollgate-exploration/branches/master/protection
required_pull_request_reviews.required_approving_review_count: 1
required_pull_request_reviews.dismiss_stale_reviews: true
required_conversation_resolution.enabled: true
allow_force_pushes.enabled: false
$ git status --short --branch  # original restored checkout
## master...origin/master [ahead 1]
$ git log -1 --oneline  # original restored checkout
162ebfd htlc-escrow: key-on-payment, measured at the primitive
```

Coverage denominators: 182/182 executable statements (coverage.py line metric),
54/54 branch destinations, zero missing/partial branches; includes generator and
CLI entrypoint, no executable exclusions. Test files are excluded, not production
logic. CLI subprocess tests include valid JSON, metrics, malformed JSON, absent
file and argument parser failure; in-process entrypoint tests measure that code.
Dependencies available: Python 3.14, jsonschema 4.26.0, pytest 9.1.1, coverage 7.16.2.
The attempted pytest-cov command was unavailable (plugin not installed); coverage.py
was used directly, with no change to the required coverage gate.

## Interpretation (offline only)

P0–P4 artifacts prepared and offline replay validated; not marked landed until P5.
Synthetic symmetric profile passes declared replay speed, resilience and economics
gates. Negatives preserve missing/stale/unsupported, fallback, one leg, wrong egress,
idle/backup, reset/decreasing counters, unmatched target/tunnel, asymmetric direction,
shared-bottleneck hints, correlated loss and spend/ledger/budget violations.
No observed goodput in these fixtures is physical measurement. No hardware acceptance,
service-window SLA, live steering, mint settlement, FIPS patch or deployment claim.

## Hypotheses / next checks

Bench must establish independent routes, actual benchmark socket progress, physical
capacity, adverse event timing, payment-lane reachability and real settlement/retry
reconciliation. Offline summary cannot supply those missing facts. B1 remains blocked.
P5 requires one independent approving review and resolved conversations; no admin bypass
or self-approval. PR/merge state will be reported separately after pushing; canonical
default inclusion must be checked before declaring this work landed.
