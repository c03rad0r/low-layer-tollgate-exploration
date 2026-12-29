# R2 — VT-01 bench preparation (file-only)

**No target execution is implemented or authorized. Hardware NOT RUN.** The replay
only expands a synthetic local manifest; its exit 0 means valid preparation, not
capability, aggregation, continuity, payment, CI or production acceptance. No
collector, target address, executable command, credentials or payment instructions
are carried in the manifest. Do not pipe its output into an execution engine.

## Reproduce the frozen schedule

From the repository root, with the existing test dependencies installed:

```sh
python experiments/virtual-transports/bench_prepare.py experiments/virtual-transports/bench-manifest.json > /var/tmp/build/c08rad0r/opencode/vt-r2-replay.json
PYTHONPATH=experiments/virtual-transports python -m pytest experiments/virtual-transports/tests/test_bench_prepare.py -q
```

The manifest is a **preparation contract**, not evidence-v1 or capture-v1. Replay
cannot create socket observations, ledger data or doctor PASS results. Schema
validation rejects unknown fields, modes, workload changes and fault actions.
Freeze a separately reviewed manifest version before changing these constraints.
Profile values are modeled shaping intentions, not observed capacities. Insertion
order of the profile object is part of the frozen file; identical input gives
identical output, without randomness, network, clock or subprocess calls.

## Design and pairing

Four comparison modes use a fixed wired client and lab-local fixed receiver:

| Mode | Meaning | Role |
|---|---|---|
| `direct` | Direct StarGate-like leg A without relay | Bypass diagnostic; not matched aggregation baseline |
| `relay_a` | A only via the same relay/encapsulation | Matched single-leg baseline |
| `relay_b` | B only via that relay/encapsulation | Matched single-leg baseline |
| `bond` | Both legs via that relay/encapsulation | Candidate, not assumed bonded |

Symmetric: 20+20 Mbit/s, 20 ms RTT each. Asymmetric: A 40 Mbit/s/20 ms,
B 5 Mbit/s/100 ms. Shared negative control: 20+20 with a shared 20 Mbit/s
cap. All are synthetic labels. Confirm independent underlays separately; two
subflows alone cannot prove aggregation. Measure raw underlays separately for
diagnosis, not as interchangeable single-leg matched baselines.

Each profile × direction × stream-count cell has 10 paired blocks in each of two
sessions (20 blocks). Forward is A-end client to B-end receiver; reverse exchanges
sender/receiver, not merely a route lookup flag. One and four streams are never
pooled, nor are profiles/directions/sessions/target classes. All four modes appear
once per block; order rotates by global block ordinal modulo four, balancing
first/last position. Keep the receiver, workload, encapsulation (except explicit
bypass), endpoints and sampling fixed. No Wi-Fi or changing remote speed-test
server; remote-target and Wi-Fi studies need separately frozen profiles.

Per mode: 10 s idle probe, 10 s warmup, then 60 s measured bulk, 1 s counters and
100 ms latency probes during bulk. Monotonic time zero for the fault timeline is
measurement start, after warmup. Disclose probe loss and missing samples; do not
substitute zero. Schedule includes 960 speed runs and 240 **separate** bond fault
trials, not invented measurements or statistically independent outcomes.

## Faults and gates frozen before sampling

Fault trials are excluded from speed pairs. On an independently authorized future
fixture, primary loss at +20 s, restoration +30 s, backup loss +40 s, restoration
+50 s must not sever management/control. This tests each leg independently; it
is **not** correlated-failure evidence. Repeat per cell/block; collect the whole
60 s including failed/zero-delivery runs. Common-relay/shared loss and static
backup policy comparisons require separate declared trials, not relabeling these.
First missed deadline through sustained recovery, FIPS session survival,
recovery goodput and interruptions need actual timestamped observations. A
suggested 5 s interruption ceiling must be human-approved before bench sampling.

Symmetric aggregation proposal: ≥20% median paired single-flow uplift over best
matched relay single leg, paired interval excluding no gain, loaded p95 RTT no
more than 20% worse. Use the existing doctor only on independently populated
[evidence-v1](README.md) with its assumptions and uncertainty. Report asymmetric
and shared-control losses too; no promise that both-active wins. Plain bond is
first; adding FIPS then isolated test-paid access is later authorization, never
silently combined with the transport baseline. No real funds or live mint.

## Evidence binding and naming

Replay emits `VT-01/<fixture>/<profile>/<direction>/<N>-streams/<session>/bNN/<mode>`;
fault trials end in `bond-fault`. This gives unique scoped prefixes. Under each,
archive `manifest.json`, `identity.json`, `raw/`, `capture.json` (if independently
supported), `evidence.json`, and `analysis.json`; keep sanitized public artifacts
separate from private socket/address/token evidence. Archive raw evidence **first**.
Record source SHA, artifact digest, OS/kernel, router versions, endpoint class,
PM/scheduler, topology and initial route/source, expected and observed egress,
MTUs, per-core CPU, benchmark socket ID, wall/monotonic window and cross-node
clock alignment. Bind receiver role, target and actual direction. Save initial,
loaded, fault and recovery counters, all ingress/egress and tunnel/physical bytes.
Do not treat route lookup as observed egress or infer missing socket association.
Use [capture-runbook.md](capture-runbook.md) for normalized saved-file translation;
this preparation tool does not ingest arbitrary saved Linux output.

## Capability checklist and stop/cleanup

Every emitted capability starts **NOT RUN**, including independent management,
endpoint capacity, actual-socket MPTCP, two mapped byte-carrying subflows, reverse
path, scheduler/backup flags, counters/MTU/CPU, clock alignment, artifact identity,
and future optional FIPS/test-payment prerequisites. A human must attach evidence
to each before target work; dry-run is not a checkmark. Unsupported actuators are
**NOT SUPPORTED** (in particular weighted scheduling is not assumed). Gate later
payment tests on authorization, isolated mint, control reachability under payload
exhaustion, retry/no-double-debit checks and independent ledger reconciliation.

The manifest freezes stop and cleanup criteria. Stop on lost management/control,
unauthorized egress/fallback, production/payment exposure, <1 GiB disk reserve,
unbounded queues or thermal limits. Missing attribution/alignment or resets
invalidate the affected run: retain it, label insufficient, and stop sampling
until corrected; never discard an inconvenient zero. Before any separately
authorized changes, capture the isolated fixture's route/shaping/flag snapshot.
Cleanup restores that snapshot, checks independent management/control and original
interfaces/routes, preserves evidence, and requires human review before releasing
reservation. If unreachable, escalate to the operator; replay has no remediation.
No labgrid reservations, PRTA runs, router commands or live cleanup occur here.
