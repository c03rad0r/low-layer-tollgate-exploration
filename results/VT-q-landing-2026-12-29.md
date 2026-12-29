# Q0–Q4 canonical landing verification — 2026-12-29

Operator: OpenCode verification agent. Repository: `c03rad0r/low-layer-tollgate-exploration` only. No nodes, deployed TollGate artifact or FIPS build used. This is offline verification, not a physical experiment.

## Raw command evidence (before interpretation)

```text
$ gh repo view c03rad0r/low-layer-tollgate-exploration --json nameWithOwner,defaultBranchRef,url
{"defaultBranchRef":{"name":"master"},"nameWithOwner":"c03rad0r/low-layer-tollgate-exploration","url":"https://github.com/c03rad0r/low-layer-tollgate-exploration"}
$ git ls-remote --symref origin HEAD
ref: refs/heads/master HEAD
ef174bf7878673bdb696dcd275777a33a88d10a5 HEAD
$ gh pr view 7 --repo c03rad0r/low-layer-tollgate-exploration --json number,title,state,mergedAt,mergeCommit,headRefName,headRefOid,baseRefName,url,statusCheckRollup,reviews
{"baseRefName":"master","headRefName":"vt-offline-capture-q0-q4","headRefOid":"3b6e6e3d04933575f5fb8dd71551e5a6922c1845","mergeCommit":{"oid":"ef174bf7878673bdb696dcd275777a33a88d10a5"},"mergedAt":"2026-12-29T19:21:18Z","number":7,"reviews":[],"state":"MERGED","statusCheckRollup":[],"title":"Add offline Linux capture-to-evidence contract and replay","url":"https://github.com/c03rad0r/low-layer-tollgate-exploration/pull/7"}
$ gh pr view 7 --repo c03rad0r/low-layer-tollgate-exploration --json mergedBy,reviewDecision,reviews,statusCheckRollup
{"mergedBy":{"id":"MDQ6VXNlcjExMDA3NDU=","is_bot":false,"login":"c03rad0r","name":"c03rad0r"},"reviewDecision":"REVIEW_REQUIRED","reviews":[],"statusCheckRollup":[]}
$ git worktree add --detach /var/tmp/build/c08rad0r/opencode/low-layer-q-verify origin/master
Preparing worktree (detached HEAD ef174bf)
HEAD is now at ef174bf Add offline Linux capture-to-evidence contract and replay (#7)
$ git rev-parse HEAD
ef174bf7878673bdb696dcd275777a33a88d10a5
$ git merge-base --is-ancestor ef174bf7878673bdb696dcd275777a33a88d10a5 origin/master
(no output; exit 0)
$ PYTHONPATH=experiments/virtual-transports COVERAGE_FILE=/var/tmp/build/c08rad0r/opencode/vt-q-verify.coverage python -m coverage run --branch --source=experiments/virtual-transports -m pytest experiments/virtual-transports/tests -q
........................................................................ [ 73%]
..........................                                               [100%]
98 passed in 14.07s
$ COVERAGE_FILE=/var/tmp/build/c08rad0r/opencode/vt-q-verify.coverage python -m coverage report -m --include='*/capture_to_evidence.py,*/bond_doctor.py,*/build_fixtures.py' --fail-under=100
Name                                                    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------------------------------------------------------
experiments/virtual-transports/bond_doctor.py             142      0     50      0   100%
experiments/virtual-transports/build_fixtures.py           40      0      4      0   100%
experiments/virtual-transports/capture_to_evidence.py     106      0     52      0   100%
---------------------------------------------------------------------------------------------------
TOTAL                                                     288      0    106      0   100%
$ PYTHONPATH=sidecar python -m pytest sidecar/tests -q
..................................................................... [ 35%]
.............................................................................................................................         [100%]
194 passed, 14 subtests passed in 8.90s
$ git status --short
(no output; clean merged tree before documentation edits)
```

All verification commands above ran against the canonical merged tree, before documentation edits. No new executable logic or coverage exclusions. The report selects all three production Python modules. Capture adapter alone: 106/106 executable statements and 52/52 branch destinations; total: 288/288 statements and 106/106 branch destinations, no partial branches.

Protection readback remains one approving review and conversation resolution required, admins not enforced. GitHub reports the owner merged PR #7, but no approving reviews or checks are recorded, and `reviewDecision` still says `REVIEW_REQUIRED`. This verifies remote inclusion, **not** a historical approval or CI pass. This agent did not merge PR #7 or alter/bypass protections.

## Q0–Q4 inspection and interpretation

- **Q0:** remote default is `master`; PR #6 is its parent and PR #7 is now included. Isolated verification worktree created from remote default. Original checkout remains `162ebfd`; prior worktrees at `d320e65` and `3b6e6e3` are preserved.
- **Q1:** versioned `capture-v1.schema.json`, authored sanitized captures and `capture-runbook.md` are landed. The supported parser profile is `linux-normalized-v1`, not arbitrary raw Linux text. Provenance, archive/derivative distinction, source capabilities and normalization obligations are explicit.
- **Q2:** file-only bounded translator is landed. Socket, window, direction and supplied context binding are checked. Missing context/counters and ambiguous associations are incomplete; unsupported/malformed formats are rejected. No synthesized payment, identity or performance context. Existing evidence-v1 schema/doctor remain compatible.
- **Q3:** merged-tree rerun confirms 98 deterministic tests, including translator → schema → doctor CLI, fallback, idle/backup versus progress, wrong route, stale/unassociated, reverse, reset, duplicates, malformed and unsupported cases. Existing sidecar suite also passes. Original test-first record remains in `VT-capture-2026-12-29.md`.
- **Q4:** PR #7 remote inclusion verified independently at `ef174bf7878673bdb696dcd275777a33a88d10a5`. The old open-PR blocker is superseded by this readback; no claim that an absent review/check occurred. Q0–Q4 bounded offline milestone is landed and locally reverified.

The original result file is retained as historical evidence, including its then-valid STOP. This result supersedes only that landing status. Tracker corrections are documentation only; their own PR remains subject to ordinary review/merge gates.

## Deferred / NOT RUN

Arbitrary raw saved `ss`/`ip`/benchmark parsing is not implemented: normalized JSON is the explicit supported contract, and source excerpts are synthetic and not parsed. Genuine raw parsing, independent evidence-semantics extensions and offline availability/outage time-series work are deferred, not new implementation in this verification. Operator assertions/digests are provenance, not independently authenticated measurements.

VT-01, VT-02 and VT-03 physical acceptance **NOT RUN**. No live capture, fleet access, labgrid, payments, FIPS changes or deployments. No benchmark or SLA claim. No new executable features or new implementation PR.
