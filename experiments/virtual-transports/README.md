# Virtual transport offline evidence v1

Read-only fixture replay; **not a hardware pass, SLA, controller, price engine, or deployment**.
No shell commands, socket collectors, network access, credentials, topology mutation or payment operations exist in the CLI.

VT-02 preparation: [datagram trace contract and decision runbook](vt02-decision-runbook.md),
with [synthetic stall fixture](datagram-fixtures/stall.json). File-only measurement
replay, not a relay or physical UDP/MPTCP result.

## Reproduce

Python 3.10+ and `jsonschema>=4.18,<5`; tests additionally require pytest and coverage.
From the repository root:

```sh
python experiments/virtual-transports/build_fixtures.py
PYTHONPATH=experiments/virtual-transports python -m coverage run --branch --source=experiments/virtual-transports --omit='*/tests/*' -m pytest experiments/virtual-transports/tests -q
python -m coverage report -m --fail-under=100
python experiments/virtual-transports/bond_doctor.py experiments/virtual-transports/fixtures/symmetric.json
python experiments/virtual-transports/bond_doctor.py experiments/virtual-transports/fixtures/negative.json
python experiments/virtual-transports/bond_doctor.py experiments/virtual-transports/fixtures/symmetric.json --metrics
(cd sidecar && python -m pytest -q)
```

Exit 0 means valid evidence analyzed, **not acceptance passed**. Exit 2 means invalid schema, JSON, arguments or input I/O. Inspect each gate's PASS/FAIL/INSUFFICIENT, never exit status as a product gate. Unknown schema versions and unknown properties are rejected. There are no live adapters. The [capture-v1 contract/runbook](capture-runbook.md) supplies a bounded offline normalized-JSON translator, not an arbitrary `ss` parser. See the runbook for attribution and full-v1-context requirements.

## R4 synthetic tariff comparison

A separate [VT-06 finite tariff replay](tariff-replay.md) compares fixed tariffs
against bounded published spare-capacity discounts on new synthetic quotes only.
It is not a live price engine and does not change evidence-v1 or its fixtures.

## Contract and identity

`evidence-v1.schema.json` is Draft 2020-12, with explicit version, strict properties and bounded enums. `symmetric.json` is entirely synthetic: 10 paired blocks across two sessions, four modes each. `negative.json` preserves failures (fallback, idle backup, wrong egress, reset, stale evidence, spend mismatch, correlated loss). `invalid.json` exercises parser failure. Generator output is byte-tested.

Each manifest retains artifact/source identity, topology, endpoint class, scheduler and scoped raw-artifact reference. Each run records wall/monotonic time, alignment, duration, workload, profile, direction, target, endpoint and tunnel. Labels such as device/address class are deliberately sanitized, not real IPs. Raw packet proofs/tokens/credentials must never enter a public fixture. Archive raw evidence separately **before** interpretation; CLI stdout is not the raw socket capture.

Measurement objects require units, measured/estimated basis, method and age. `missing`, `stale`, and `unsupported` require null, never zero. Producers decide freshness using a frozen sampling contract and mark stale explicitly; the replay tool does not reinterpret wall-clock age. Counter scope is the actual benchmark socket in the stated direction; reset, decreasing or missing counters invalidate bond proof. Idle/backup does not prove aggregation. Negotiation alone does not establish useful multipath. Expected/observed route, device and sanitized address class must agree.

## Analysis boundaries

Observations, hypotheses (only producer-provided bounded hints) and advice are distinct. Hints cover capacity caps, MTU, CPU, shared bottlenecks and RTT asymmetry; they are **not causal findings**. No auto-remediation is emitted.

Four baseline modes: direct StarGate, same receiver via relay on A, via relay on B, both through relay. Blocks require the same session/block, target, endpoint, encapsulation, workload and duration; profiles/directions/workloads are never pooled. Unmatched, missing, duplicate, fallback or stale runs yield INSUFFICIENT rather than disappearing. Report single-flow and multi-flow profiles separately. Lab-local/remote and wired/Wi-Fi require separate profiles.

Speed compares bond to the best contemporaneous single leg per block, not a sum of rates. Reports median paired fractional uplift, spread, a conservative distribution-free >=95% order-statistic interval for the population median (independent blocks assumed), and median paired loaded-p95-RTT ratio. Require at least 10 blocks/two sessions, declared uplift, lower confidence bound >0 and RTT bound. The interval does not establish independent underlays or physical capacity. Relay-only regression and both-active regression are separate observations. An asymmetric bond may legitimately lose. Zero-reference rates cannot establish relative gain. Failed/zero-delivery runs remain visible.

Resilience uses declared primary-failure events: p50/p95 interruption, session survival and minimum recovered rate. Unknown evidence or correlated events prevent an independent-primary claim; shared/common loss remains disclosed. Producers must measure first missed deadline to sustained recovery and independently inject failures. This small v1 summary does not calculate service-window availability, contact fraction, outage distribution or compare static backup; those require raw time-series evidence and bench validation, not an inferred SLA. PASS here is only the frozen replay gate.

Economics reconciles fixed quote revision/direction/scope, control allowance, independent bytes, authoritative meter, buyer net/refund and seller ledger within declared rounding and buyer cap/authorization. It reports msat per delivered **GB and GiB**, with zero delivery as null and separately counted. No live mint or redemption verification is claimed; settlement/retry evidence remains a bench acceptance requirement. V1 supports the server-tunnel meter only; FMP/time/reservation tariffs require a new explicit schema/product, never silently relabel leg bytes.

Headroom = estimated usable capacity minus carried load; utilization = carried/capacity; payload efficiency = delivered/wire. Units and method/age remain in the manifest. Unknown/stale/zero capacity means unknown ratios, not spare capacity. Negative headroom is retained. Idle traffic is not a capacity estimate. Shared bottlenecks, reserve and correlated failure require joint calibration; no discount or promotion is inferred.

## Additive R3 synthetic availability replay

The separate [availability-v1 contract and CLI](availability-replay.md) now calculate
service-window/observed availability, unknown time, outage durations, sustained
recovery and matched single/static-backup contrasts from synthetic time series.
This addresses the synthetic portion of the v1 limitation above without changing
v1, its gates, or its requirement for bench validation. No SLA is inferred.

## Bounded export and offline Grafana

`--metrics` emits latest manifest sample per direction/mode, with only fixture (`synthetic|sanitized`), direction, mode and leg (`a|b|aggregate`) labels. At most 48 label tuples; no run IDs, targets, sessions, addresses, quotes or tokens. Do not mix multiple profiles into a scrape: latest manifest sample wins explicitly, and dashboards are not the analysis source. Goodput/latency/spend/headroom omit unavailable samples; availability gauges preserve absence rather than converting it to zero. Counter progress is omitted on reset/unknown evidence. Metrics are gauges for a replay sample, not cumulative counters or a live loss estimator.

`grafana-offline.json` is an importable **offline template**, not a fleet dashboard deployment. Bind an isolated Prometheus data source after importing; null gaps are not connected. Raw manifests and CLI JSON are authoritative for matched gates, uncertainty and reconciliation. The dashboard compares the four mode labels and shows subflow progress, latency, failures, spend and headroom. It cannot certify independent routes, physical acceptance, payment reachability or settlement.

basic-go and Hermes may consume the JSON schema as a file contract, or invoke the CLI and parse its JSON. Neither needs a Python import, bench inventory, controller actions or credentials. A future adapter must independently prove actual socket and reverse direction, annotate missing/stale/unsupported/reset, preserve raw inputs, and stay read-only by default. No edits to those repositories are part of this track.
