# R3 — synthetic availability/outage replay

This file-only CLI accepts `availability-v1.schema.json`, a **separate additive
contract**. It neither changes nor generates evidence-v1 or its acceptance gates.
No network, live operations, controller, payments or SLA are involved.

```sh
python experiments/virtual-transports/availability.py experiments/virtual-transports/availability-fixtures/replay.json
```

Exit 0 means valid replay, including failed/zero-delivery runs; exit 2 means invalid
input. Output is deterministic JSON. `availability-fixtures/expected.json` records
the entire expected CLI output, asserted by both import and subprocess tests.

## Frozen sample semantics

- One service window, workload and direction per document; scenarios retain their
  own declared independent/correlated fault model, fault/restoration timeline and
  common/backup dependencies. These labels describe synthetic inputs, not inferred
  physical independence. Samples describe measured **useful** rate in Mbps and
  workload latency in ms, held constant over half-open monotonic intervals.
- Samples must tile the entire positive service window in order, without gaps or
  overlaps. Encode unobserved, stale or unsupported time explicitly using null
  rate or latency. Non-finite/negative readings, duplicate modes/scenario IDs,
  unknown fields/versions and faults outside the window are rejected.
- Available means rate >= declared positive minimum **and** latency <= declared
  maximum, inclusive. If either measurement is null, time is conservatively
  unknown (even if the other reading would fail). Zero rate is observed failure,
  not unknown. Fixture thresholds are 5 Mbps, 50 ms, 2 s sustained recovery.
- `availability_window_fraction = available_s / service_window_s` is the known
  available fraction of the full stated window, not a claim that unknown time
  failed. `availability_observed_fraction = available_s / observed_s`, or null
  with no observations. Available + unavailable + unknown equals the window.
- An outage starts at the first failing interval boundary. Recovery starts at
  the first available boundary and is confirmed only after contiguous available
  time >= the recovery threshold (confirmation can lie inside an interval).
  A shorter good burst followed by failure remains part of that outage's
  interruption duration, although it still counts as available time above.
- Unknown time breaks continuity: the active outage is right-censored at the
  unknown interval's start, without claiming recovery. A later failing interval
  starts another observed episode. Window-end outages are also right-censored,
  including good tails too short to confirm recovery. Start-of-window failures
  start at the window boundary; earlier history is unknown.
- Outage durations run from observed failure to recovery **start**, not its later
  confirmation. Censored durations are lower bounds. p50/p95 use linear
  interpolation over completed episodes only (null if none); inspect censored
  episodes separately, never treat these percentiles as all-fault performance.
- Delivery bytes, outcome and nullable session survival are explicitly supplied
  synthetic observations, not inferred from availability. Failed and zero-byte
  runs are preserved, not filtered or converted into acceptance passes.

## Comparisons and limits

Within a scenario, static-backup minus each available single-leg full-window
fraction is computed from seconds divided by the common window. Null means no
static-backup mode; an empty map means no supported single baseline. No modes or
fault models are pooled. The fixture models ideal instantaneous authorized backup
for independent A loss/restoration then B loss/restoration; it is deliberately not
a measured failover implementation. Its 100% fraction versus 60%/80% singles is
only a synthetic contrast. Common-relay loss gives all three modes 60%: redundancy
does not remove the shared dependency. A failed zero-delivery bond has 5 s known
failure and 5 s unknown. Unit tests separately exercise latency violations,
flapping, sustained recovery and censoring.

This replay does not validate causation, physical faults, fault/session survival,
contact fraction, speed uplift, payment reachability, clocks or a deployed SLA.
No speed-and-resilience combined claim is emitted. Bench acceptance stays NOT RUN.
