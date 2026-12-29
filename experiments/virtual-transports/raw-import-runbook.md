# R1 saved-source importer — offline, not physical acceptance

`raw_to_capture.py` reads one local UTF-8 JSON bundle, never executes `command`
strings, opens endpoints or collects anything. `raw-bundle-v1.schema.json` is the
manifest contract. `raw-bundles/synthetic.json` is wholly authored/sanitized test
material, NOT a Linux capture. Its independent socket observations are modeled,
not discovered by this importer. Physical VT-01/02/03 **NOT RUN**.

## Exact supported profiles

- `iproute2-6.1-route-get-json`, version `iproute2-6.1.0`: saved `ip -j route get`
  JSON array with exactly one unicast object and nonempty `dev`. Maps ONLY `dev`
  to normalized route prediction. Rejects `multipath`, `nexthops`, `nhid`,
  `error`, `deleted`, non-unicast type, absent/null dev and multiple candidates.
  Other route diagnostic fields are retained in the source excerpt, not interpreted.
  A route prediction is not observed packet egress or subflow/device association.
  The existing capture-v1 translator places this lookup in the legacy evidence-v1
  `socket.observed_route` field. In R1 that field remains ONLY a route prediction:
  a mismatch is a diagnostic veto, not proof of actual wrong packet egress, and a
  match cannot prove a bond. Actual per-flow device associations and useful-byte
  counters must be independently attested in observations. The importer envelope
  explicitly reports `diagnostics.route_basis=lookup-prediction-only` and
  `egress_basis=independent-observations-only`; retain it with doctor output.
- `iperf3-3.12-tcp-json`, version `iperf 3.12`: saved client-side `-J` TCP JSON,
  one connected stream, no omitted warm-up or bidirectional mode. Requires
  `start.version`, `start.test_start.{protocol,num_streams,omit,reverse}`,
  `start.connected[0].socket`, `end.sum_received` and one
  `end.streams[0].receiver`. Summary/stream start/end/seconds/bytes/sender must
  agree; receiver socket must match the process-local connected socket. Relative
  start must be 0 and end/seconds exactly the declared manifest duration (no
  tolerance or rounding-based alignment). In pinned 3.12 the stream receiver's
  `seconds` is local `end_time`, while its `end` and aggregate receiver `seconds`
  use `receiver_time`; differing values are conservatively incomplete, not rounded
  or repaired. Client forward summaries have sender
  true, reverse false: this flag describes the reporting stream's local role,
  NOT whether the bytes are receiver delivery. Only receiver `bytes` is imported;
  never use `sum_sent`, rates, TCP RTT or interface counters as a substitute.
  `loaded_rtt_ms` is always null: iperf does not provide loaded p95 here.

Profile field semantics were checked against pinned upstream source (not a live
capture): [iproute2 v6.1.0 `print_route`, `print_rta_multipath`, `iproute_get`](https://github.com/iproute2/iproute2/blob/v6.1.0/ip/iproute.c)
and [iperf 3.12 `iperf_on_test_start`, `iperf_print_results`](https://github.com/esnet/iperf/blob/3.12/src/iperf_api.c).
Tests use minimal synthetic excerpts, not a claim of exhaustive version compatibility.
Unknown versions, UDP/SCTP, parallel streams, JSON streaming, server-side forward
reports, warm-up, route tables and all arbitrary `ss` text are unsupported.

## Manifest and independent observations

Required `clock` documents the producer's aligned monotonic clock. Each source has
`profile`, exact `version`, archived `command`, `output` text and independently
verified `socket_id`, `direction`, `start_s`, `end_s`. The tool does NOT establish
these bindings from endpoints, a numeric iperf fd or timestamps. Producers must
archive namespace/policy lookup inputs and cross-tool socket/process/clock
association. A command string is provenance, not executable or a validated command.
Retain original bytes privately before sanitization as in the capture runbook.

`provenance` uses the existing capture-v1 provenance contract (kernel/ss/ip/benchmark
versions, association_method, linux-normalized-v1 profile). `observations` contains
capture-v1 top-level fields EXCEPT provenance, route and benchmark; those three
keys must be absent, not silently overridden. Include independently verified socket
negotiation/fallback and zero-to-two normalized flow observations, plus optional
independently sourced evidence_context/context_binding. Never copy synthetic
observations into real inputs. No `ss` parser is supported: when socket negotiation,
association or other required normalized facts are unknown, use observations null;
the result is incomplete with capture null. Missing verified useful per-leg counter
semantics must remain null in supplied flows, not raw ss bytes or apportioned totals.

The manifest's source window/socket/direction must match observations. The importer
checks associations declared in the manifest, not their real-world truth. Stale or
ambiguous sources yield incomplete with no normalized output. Existing capture
translator/doctor still check flow scope, resets, idle/backup status and context;
normalization is never acceptance. Price/payment/resilience/context are never created.

## Bounds, replay and archive

Bundle read bound: 1 MiB. Exactly two embedded source texts, each 1–16384 characters;
source commands <=2048 characters. UTF-8, duplicate-key, nonfinite JSON, schema and
I/O failures are rejected. No external paths or includes inside a bundle are read.
All JSON output forbids nonfinite values. API callers must impose their own total
input byte bound; `translate` checks structural/field bounds and finite values.

```sh
python experiments/virtual-transports/raw_to_capture.py experiments/virtual-transports/raw-bundles/synthetic.json --capture-out /path/to/normalized.json
python experiments/virtual-transports/capture_to_evidence.py /path/to/normalized.json
```

First command exits 0/normalized; second deliberately exits 1/incomplete (no context).
With independently provided complete context and binding, use the existing
`capture_to_evidence.py --evidence-out` then `bond_doctor.py` flow. Tests exercise
this full CLI chain using explicitly synthetic context only.

Importer exits 0/normalized, 1/incomplete, 2/rejected. Only normalized writes
`--capture-out`; same resolved path as input is refused. Pre-existing output remains
on incomplete/rejected: inspect status, not file existence. Archive stdout envelope,
bundle, normalized output and subsequent evidence/doctor report. Envelope hashes
cover exact bundle bytes and each source output string UTF-8 encoding, with source
byte lengths/profiles/versions. These are sanitized embedded-source hashes, not
original private artifact hashes or authentication. The bundle preserves clock and
all producer attestations; normalized provenance carries the source excerpts. Keep
both, not only the normalized derivative. No live capture, fleet, labgrid, payment,
FIPS or deployment operation belongs to this milestone.
