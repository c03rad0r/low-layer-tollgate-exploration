# R4 / VT-06: finite synthetic tariff replay

This **offline model** compares identical exogenous demand/failure ticks under fixed
published tariffs and bounded published spare-capacity discounts. No live operations,
pricing, payments, network access, service guarantee or controller. Additive contract:
not evidence-v1, not a directional FMP or real server meter. The fixtures are authored
synthetic byte-scale examples, not measured network capacity or calibrated latency.

## Reproduce

```sh
python experiments/virtual-transports/tariff_replay.py experiments/virtual-transports/fixtures/tariff-replay/tariff-replay.json
PYTHONPATH=experiments/virtual-transports python -m pytest experiments/virtual-transports/tests/test_tariff_replay.py -q
```

Stdout is deterministic sorted JSON, byte-tested against the committed
`fixtures/tariff-replay/tariff-replay.expected.json`. Exit 0 means valid simulation,
not product acceptance; 2 means invalid input. Input is bounded to 2 MB, 1000 ticks,
two legs and integer quantities. Strict JSON Schema and semantic checks reject
unknown fields, non-synthetic manifests, mismatched legs and floor > tariff.

## Frozen model and units

- Every tick is one second. Capacity, background and reserve are bytes per tick;
  demand is useful bytes for that tick (no backlog carried). Byte delivery is ideal
  and lossless on eligible legs, with no headers, retries, payment or wire-meter
  claims. Failures are explicitly supplied per leg. Shared failure can be represented
  by both failed legs or unavailable shared capacity. Demand does not react to price.
- `price` and `floor` are integer synthetic msat per delivered byte. `discount_bps`
  is published up front, bounded 0–5000 (50%). Discount rounds **up** to integer
  msat/byte and never crosses the floor. A single buyer's cumulative budget covers
  the complete run; fixed and discounted runs each start with the same cap.
- First occurrence of `quote_id` accepts an immutable price vector. Reuse never
  reprices, including after failure/restoration or stale samples. Only a **new** ID
  can receive a new discount. Discount requires positive demand and positive
  reserve/latency-limited capacity and shared headroom. Low utilization alone does
  not imply discount. Idle acceptance remains at the fixed tariff when reused.
- Fresh known usable capacity is an explicit synthetic estimate, never derived from
  idle counters. `fresh=false` or `capacity=null` prohibits allocation and new
  discounts. Null denominators stay null in utilization/reserve output.
- Leg room = max(0, capacity - background - reserve). Shared room uses the same
  expression and caps the **sum**, not each leg independently. No shared object
  means explicitly modeled independent capacity, not unknown shared capacity.
- Modeled loaded latency = base + slope × (background + allocated)/capacity, ms.
  Unknown base prohibits allocation. The integer latency allowance is calculated
  before allocation and capped by leg room; no extra bytes exceed the ceiling.
  Shared capacity imposes a hard rate cap but adds no latency in this simple model.
  Latency is null when no useful bytes are delivered (not an idle latency claim).
- Allocate eligible room in increasing accepted-price order, tie by leg name.
  Bound every integer byte by remaining demand, leg allowance, shared allowance
  and affordable budget. Free synthetic tariffs are supported. Reserve is never
  consumed by *new* allocation; pre-existing background overload is preserved
  and disclosed as low/negative remaining reserve, not magically repaired.

Rows retain delivery, cumulative spend, utilization (background + delivery divided
by fresh capacity), remaining reserve and worst active-leg modeled latency.
Summaries give mean delivery over **all** one-second ticks (including idle/failure),
unmet-demand ticks, zero-delivery ticks (including idle), price-vector changes and
allocation-vector changes between consecutive ticks. These stability counts are
not hysteresis or a calibrated oscillation metric. Failure rows remain in the output
for direct outage comparison; this is not R3 availability or recovery analysis.

## Limits

The example intentionally shows reserve, latency and shared caps preventing a
pricing discount from creating capacity. Cheap-leg overload cannot spill past the
backup's limits; stale/unknown data fail closed even for accepted prices. Results
cannot promote automatic pricing, establish an SLA, prove payment enforcement or
justify live steering. Physical calibration and separately authorized acceptance
remain NOT RUN. See `results/VT-r4-2026-12-29.md` for exact local evidence.
