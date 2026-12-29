# VT offline capture replay — 2026-12-29

Operator: OpenCode implementation agent, local offline fixtures only. No nodes,
FIPS build/revision, or TollGate deployed artifact used. Target repository:
`c03rad0r/low-layer-tollgate-exploration` only.

## Raw command evidence (before interpretation)

Base verification:

```text
$ git ls-remote origin HEAD refs/heads/master refs/heads/main
5c6ef355d8444b0e09047a0443ae5bae05098887 HEAD
5c6ef355d8444b0e09047a0443ae5bae05098887 refs/heads/master
$ gh repo view c03rad0r/low-layer-tollgate-exploration --json defaultBranchRef,viewerPermission
{"defaultBranchRef":{"name":"master"},"viewerPermission":"ADMIN"}
$ git worktree add -b vt-offline-capture-q0-q4 /var/tmp/build/c08rad0r/opencode/low-layer-vt-capture origin/master
Preparing worktree (new branch 'vt-offline-capture-q0-q4')
branch 'vt-offline-capture-q0-q4' set up to track 'origin/master'.
HEAD is now at 5c6ef35 Add offline virtual transport evidence contract and read-only bond doctor (#6)
```

Original checkout remained `162ebfd9a1aeac95155ff878568ed269994e26ec`;
existing offline worktree remained `d320e65` on `vt-offline-evidence`.
Neither was reset, cleaned, switched or edited.

Test-first red:

```text
$ PYTHONPATH=experiments/virtual-transports python -m pytest experiments/virtual-transports/tests/test_capture.py -q
E ModuleNotFoundError: No module named 'capture_to_evidence'
1 error in 0.21s
exit 2
```

Existing sidecar:

```text
$ PYTHONPATH=sidecar python -m pytest sidecar/tests -q
194 passed, 14 subtests passed in 1.80s
```

Final offline validation (no executable source exclusions; report selects every
production module, including all new executable logic):

```text
$ PYTHONPATH=experiments/virtual-transports COVERAGE_FILE=/var/tmp/build/c08rad0r/opencode/vt-capture.coverage python -m coverage run --branch --source=experiments/virtual-transports -m pytest experiments/virtual-transports/tests -q
........................................................................ [ 73%]
..........................                                               [100%]
98 passed in 9.18s
$ COVERAGE_FILE=/var/tmp/build/c08rad0r/opencode/vt-capture.coverage python -m coverage report -m --include='*/capture_to_evidence.py,*/bond_doctor.py,*/build_fixtures.py' --fail-under=100
Name                                                    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------------------------------------------------------
experiments/virtual-transports/bond_doctor.py             142      0     50      0   100%
experiments/virtual-transports/build_fixtures.py           40      0      4      0   100%
experiments/virtual-transports/capture_to_evidence.py     106      0     52      0   100%
---------------------------------------------------------------------------------------------------
TOTAL                                                     288      0    106      0   100%
```

New adapter: **106/106 executable statements, 52/52 branch destinations**, zero
missing lines or partial branches, no coverage pragmas/exclusions. The 98 tests
include all 64 existing offline tests and 34 capture tests. End-to-end subprocess
replay writes v1 output, validates it and invokes the unchanged doctor CLI.

Protection readback:

```text
$ gh api repos/c03rad0r/low-layer-tollgate-exploration/rules/branches/master
[]
$ gh api repos/c03rad0r/low-layer-tollgate-exploration/branches/master/protection
required_pull_request_reviews.required_approving_review_count: 1
dismiss_stale_reviews: true
required_conversation_resolution.enabled: true
enforce_admins.enabled: false
```

The latter is an extract of the returned object. Admin privilege is **not** used
to bypass the one-review requirement. Human approval is a landing gate.

## Local review

A separate read-only agent review found context-association, computed non-finite
rate and derivative-vs-original provenance gaps. Fixed with an exact-context digest
and socket binding, computed-output finite validation/strict JSON serialization,
and preservation of the supplied original archive reference. Regression tests
cover unrelated context, tiny windows and provenance preservation. Re-review found
no remaining blockers and independently reran 98 tests. This is **not human GitHub
approval** and does not satisfy protected-master review.

## Interpretation and boundaries

PR #6 landed P0–P5 as canonical master
`5c6ef355d8444b0e09047a0443ae5bae05098887`. Its local offline results
remain in `VT-offline-2026-12-29.md`; no physical conclusions are added here.
This slice supplies a versioned normalized file contract, not an arbitrary
Linux-text parser or a live collector. Counter attribution remains an explicit
producer responsibility documented in the runbook. Raw examples are authored,
sanitized synthetic Linux-shaped examples, not observations of a real machine.

Missing v1 context (especially quote, wire bytes, artifact identity) yields
incomplete, never a zero-filled manifest. A supplied complete v1 context is
validated and single-run/window/direction matched before replacement of the
socket and receiver fields. The CLI reports a digest of the exact input bytes.

VT-01, VT-02 and VT-03: **NOT RUN**. No fleet/hardware/network capture,
payments, deployments or FIPS changes. Q4 remains pending review/checks and
canonical merge verification; open PR is not completion.

## Q4 landing gate readback

PR: https://github.com/c03rad0r/low-layer-tollgate-exploration/pull/7
Initial implementation commit: `f6d28150bc9edf02c1215540d0066cb7f18834f4`.
This follow-up records the gate; final PR head is available in Git/PR metadata.

```text
$ gh pr view 7 --repo c03rad0r/low-layer-tollgate-exploration --json url,state,headRefOid,baseRefName,reviewDecision,reviews,statusCheckRollup,mergeStateStatus,mergeable,mergeCommit
{"baseRefName":"master","headRefOid":"f6d28150bc9edf02c1215540d0066cb7f18834f4","mergeCommit":null,"mergeStateStatus":"BLOCKED","mergeable":"MERGEABLE","reviewDecision":"REVIEW_REQUIRED","reviews":[],"state":"OPEN","statusCheckRollup":[],"url":"https://github.com/c03rad0r/low-layer-tollgate-exploration/pull/7"}
$ gh pr checks 7 --repo c03rad0r/low-layer-tollgate-exploration
no checks reported on the 'vt-offline-capture-q0-q4' branch
exit 1
$ git ls-remote origin HEAD refs/heads/master refs/heads/vt-offline-capture-q0-q4
5c6ef355d8444b0e09047a0443ae5bae05098887 HEAD
5c6ef355d8444b0e09047a0443ae5bae05098887 refs/heads/master
f6d28150bc9edf02c1215540d0066cb7f18834f4 refs/heads/vt-offline-capture-q0-q4
```

**STOP: one human approving review required; no reviews present.** No checks are
reported, which is not a CI pass. No merge attempted, no admin override, no
protection change. Canonical default remains PR #6 merge, not this implementation.
Q0–Q3 prepared and locally verified; Q4 blocked and Q0–Q4 not complete.
