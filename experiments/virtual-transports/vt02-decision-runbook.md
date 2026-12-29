# VT-02 offline preparation and future decision runbook

Physical VT-01 / VT-02 / VT-03: **NOT RUN**. This slice authorizes files only,
not sockets, a relay, reservations, fleet captures, payments, FIPS builds or
private-patch publication. Future physical VT-02 needs separate authorization
and the real matched VT-01 baseline first.

## Reproduce the synthetic measurement test

From repository root:

```sh
python experiments/virtual-transports/datagram_replay.py experiments/virtual-transports/datagram-fixtures/stall.json
```

Exit 0 means valid replay, **not acceptance**. Expected per-run verdicts:
`datagram-baseline: PASS_SYNTHETIC`, `ordered-stream: REJECT`. Baseline has
7/7 on-time sends. Stream has 5/7 on-time and 2/7 late, a 300 ms observed
delivery gap and recovery confirmed at 420 ms (270 ms after first missed
deadline at 150 ms). No stream queue sample exists: its peak is null, not an
estimate. Rejection follows known deadline, gap and recovery violations even
though buffer evidence is insufficient. CLI malformed/oversize input exits 2.
The fixture demonstrates measurement behavior, not UDP/MPTCP performance.

## Contract and interpretation

`datagram-v1.schema.json` is a closed versioned synthetic contract. There is
one shared send list, one run ID and exactly two modes, so workloads cannot
drift between baseline and stalled stream. Sequence IDs are identities;
ordering uses send-list rank, not numerical ID magnitude. Send times strictly
increase; arrivals are nondecreasing (ties retain supplied order). Payload
sizes are 1–65507 bytes; oversize datagrams are rejected, not fragmented.
The CLI reads at most 4,000,001 bytes and rejects above 4,000,000. Arrays,
integers, labels and clock horizon are bounded by the schema. No payload,
path following, external fetching or live socket is supported.

All times are integer milliseconds on **one shared synthetic clock**.
`observed_ms` contains closed, positive, disjoint intervals; touching intervals
must be consolidated. Complete observation from send through its inclusive
`send + deadline_ms` is required for a deadline classification. Exactly at
deadline is on time. First arrival decides; repeats count as duplicates.
A first arrival behind the highest delivered send rank counts as reordered;
duplicates never increment reorder or create useful deliveries. A send with
complete deadline observation but no arrival is `not_observed_by_deadline`,
not loss. A gap/truncated deadline window is `unknown`, even if an arrival
is present elsewhere. A known late first-arrival time is retained in the
outcome record even when deadline status is unknown. Every send appears once
in the four-category denominator; duplicate/reordered counts are separate.
No physical loss percentage is produced.

Longest observed delivery gap includes left/right **censored** silence at
observation/load boundaries, using unique first arrivals only. It never
bridges an observation hole or an idle interval: offered load continues from
a send until the next send or `max_send_gap_ms`, whichever ends first; the
last send extends through its deadline. Consequently a reported maximum is
an observed lower bound, not an assertion about hidden time. Empty observation
returns null; observed zero delivery still reports observed silence.

Recovery starts at the first missed deadline and needs on-time sends spanning
`recovery_hold_ms`, with successive send spacing at most `max_send_gap_ms`
and continuous observation through confirmation. A late/not-observed send
resets the candidate; unknown time censors/reset it. Confirmation is the
latest arrival needed for the qualifying on-time sends (including reordered
arrivals); interruption is confirmation minus first missed deadline. Observation
holes between sends set `recovery_censored` and preclude a pass even if no send
window itself overlaps the hole. This is a sampled deadline recovery, not a continuous
rate/session-survival claim. Unconfirmed recovery remains explicit/null.
Availability.py is deliberately not reused: it integrates tiled rate/latency
samples, whereas this contract classifies per-send deadlines. Mapping sparse
arrivals to its availability windows would invent observations.

Queue peak is the maximum of independently supplied queue samples only;
empty samples mean null. A sampled peak is not proof of a continuous buffer
ceiling. Known violations produce `REJECT`; otherwise unknown deadline time,
missing queue/gap evidence or unrecovered misses produce `INSUFFICIENT`.
Otherwise `PASS_SYNTHETIC` validates only the supplied synthetic samples.
Ceilings are inclusive: equality passes. Actual future acceptance needs the
additional evidence below, not merely this replay verdict.

## Future matched comparison (not executed here)

Freeze a signed-off workload/threshold sheet **before sampling**, including:

| Dimension | Required fixed ceiling / minimum |
|---|---|
| Workload | packet size distribution, MTU boundary and oversize policy, send rate, direction, duration, warmup, sample interval, offered-load gap definition |
| Clock | validated shared-clock error bound materially smaller than deadline; local monotonic clocks, alignment procedure and drift bounds |
| Deadline | max useful latency, permitted miss count/fraction with denominator and exact-deadline convention |
| Stall | max continuous no-useful-delivery interval under load; handling of censored intervals |
| Buffer | hard byte/frame cap at every framing/stream queue, sampling resolution, cap/drop instrumentation and overflow policy |
| Recovery | maximum interruption, minimum recovered useful rate, sustain duration, session survival criterion |
| Speed | useful delivered goodput uplift over matched baseline, paired uncertainty, loaded latency penalty |
| Cost | permitted billable wire/control/retry bytes, spend and backup authorization; payment reachability on exhaustion |

Do not choose thresholds after viewing outcomes. The illustrative replay uses
50 ms deadlines, 0 permitted late/missing deadlines, 150 ms stall, 100-byte
sampled queue cap, 250 ms recovery, 100 ms hold and 100 ms send spacing. These
are synthetic examples, **not adopted product or physical acceptance limits**.

Compare separately: (A) native UDP with explicit underlay/failover policy;
(B) existing FIPS TCP over a verified compatible TCP/MPTCP connection;
(C) disposable datagram-preserving length-framed carrier over the actual
TCP/MPTCP stream. A future relay must preserve datagram boundaries and reject
oversize/malformed/truncated frames with bounded allocations. Framing does
not remove ordered-stream head-of-line stalls. MPTCP combines subflows of a
compatible connection, not arbitrary UDP or weighted multi-WAN magic.
Review dormant carrier scaffolding privately before any separately authorized
implementation, rather than treating it as deployed.

Required artifacts per mode/profile/direction/repetition:

* Source/build SHAs, artifact digests, kernel/OS/FIPS versions, MTU/MSS,
  scheduler/path-manager configuration, topology and shared dependencies.
* Same numbered timestamped sends and complete receiver arrivals; captures
  with explicit begin/end and drop/truncation counters, clock alignment/error,
  source/receiver roles and independently attributable socket IDs.
* For B/C: negotiated MPTCP versus TCP fallback for **the actual measured
  socket**, established subflows mapped to intended interfaces/routes, and
  timestamped per-subflow useful traffic counters/captures proving activity.
  Two idle subflows, route prediction or unrelated iperf are not proof.
  For A: prove actual UDP egress/receiver traffic and no unintended relay.
* Fault timeline and both ends' packet/counter ground truth for independent
  and burst loss, asymmetry, reorder, MTU/oversize, subflow cut/restoration,
  saturation, correlated/shared failures and the shared-bottleneck negative
  control. Freeze pairing/interleaving and repetition counts first.
* Independent bounded-queue instrumentation at every carrier endpoint, CPU,
  raw delivered useful bytes, wire/retransmit/reinjection bytes, session and
  FIPS MMP/control observations. Outer reliable ordering can hide underlay
  loss/reordering from FIPS; MMP alone is not packet ground truth.
* Evidence that TollGate authorization, agreed metering and payment/control
  reachability survive payload pause/exhaustion; no unauthorized expensive
  backup substitution or double billing. Future test ecash only.

Decision: any verified deadline/stall/buffer/recovery ceiling violation is
`REJECT` for the declared latency workload, even if throughput is faster.
Missing, stale, truncated, unaligned, ambiguous socket attribution, fallback,
unmeasured queues or inadequate repetitions are `INSUFFICIENT`, never a pass
or evidence of packet loss. Preserve violations when other evidence is
missing. With complete evidence, separately decide **speed**, **resilience**
and **cost**; do not trade a failed cost/latency gate for a speed claim or
assemble a combined claim from different policies. Reject C if it has no
predeclared useful continuity/goodput benefit over native UDP/failover.
Keeping TCP/MPTCP for compatible workloads does not endorse C for latency
traffic. Native datagram multipath remains a later decision, not an automatic
consequence of UDP passing through a stream.

FIPS identity and mesh next-hop routing remain unchanged. TollGate controls
priced/authorized endpoint transport access, not global mesh routing.
