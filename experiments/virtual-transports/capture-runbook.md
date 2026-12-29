# Q1 normalized Linux capture v1 runbook

## Scope and status

**All files in `captures/` are wholly synthetic, sanitized test inputs. No Linux socket,
route, or benchmark capture was performed to create them.** They establish an offline
normalization/translation contract, not hardware acceptance, performance, independent
underlays, settlement, an SLA, or a live adapter. The optional source excerpts are
invented illustrations explicitly marked SYNTHETIC, not literal tool output.

`capture-v1.schema.json` (Draft 2020-12) is the module-level input contract for
`capture_to_evidence.py`. `provenance.parser_profile` must be
`linux-normalized-v1`. This is **normalized JSON, not a universal ss parser**:
iproute2/kernel versions, fields and counter meanings differ. Arbitrary source
profiles, absent/unknown versions, null routes and unknown keys are rejected, not
silently mapped to a successful synthetic default.

A separate [R1 saved-source importer](raw-import-runbook.md) now supports only
pinned route-get and single-stream iperf JSON profiles plus independently supplied
normalized socket observations. This does not add a generic ss parser or collection.

## Future read-only source examples — NOT executed

The following are proposed operator commands only; none was executed for these
fixtures. Inspect installed command help and local permissions first. Versions and
source availability must be recorded rather than guessed. Run only on an authorized
bench; check disk space before writing on any fleet node. These queries neither
start workloads nor change routes, links, addresses, sysctls or MPTCP endpoints.

```sh
df -h .
uname -r
ss -V
ip -V
ss -tinM
ss -tine
ip -j address show
ip -j route show
ip -j route get <peer-address> from <source-address>
```

Angle-bracket values are placeholders, not executable targets. `ss -M` support and
socket details vary by kernel/iproute2 build. A route lookup is a prediction under
the specified lookup inputs, not evidence that a specific subflow actually used that
egress. A future producer must retain relevant namespace, address-family, policy
lookup inputs and independent egress evidence in the private archive. Never use a
route add/delete, endpoint mutation, failure injection, controller action or payment
command as part of this read-only collection path.

For the benchmark, archive its existing direction-specific delivery report, loaded
p95 RTT method, exact invocation and version. Consult its version/help command only
after choosing an authorized tool. No generic benchmark command here launches
traffic, and no benchmark results are claimed. Missing or unsupported observations
must remain missing; neither an idle ss RTT nor interface counters may replace them.

## Archive before interpretation

1. Before future collection, write `results/<id>-<date>.md` with date, operator,
   sanitized node labels, FIPS version/revision if applicable, TollGate commit,
   exact commands, clock alignment and intended socket/direction/window. Keep raw
   stdout and stderr plus exit status first, interpretation second.
2. Store original outputs and a manifest privately with restricted access, outside
   public fixtures. Record source tool/kernel versions, timestamps/clock bases,
   command inputs, socket-to-process/workload association, counter field names,
   units and semantics. Record absence/unsupported commands explicitly. Raw outputs
   may contain IPs, cookies, credentials or other identifying material.
3. Hash the original artifact bytes before sanitizing or interpreting them; retain
   hash algorithm (SHA-256), digest, byte length, archival reference and collection
   manifest. For example, a future local `sha256sum <archived-file>` is read-only;
   it was not run on a live source here. Separately hash sanitized and normalized
   derivatives and record their mapping to the private originals. Do not equate
   hashes of different formats or of sanitized text with the original capture hash.
4. Sanitize endpoint/socket/subflow/device labels consistently while preserving
   identity distinctions and mismatch evidence. Never publish raw packet proofs,
   tokens, payment credentials, real endpoint identifiers or private bench inventory.
   Optional `provenance.raw_sources` contains at most 16 bounded sanitized excerpts,
   each with required `source`, `command`, `version`, `output`; it is not the archive.
5. Independently review normalization and identity/counter provenance. The synthetic
   labels and provenance in these fixtures must never be copied into a real capture
   to fill unknown fields. Unknown required route/device identity cannot be encoded
   as null in this contract: retain raw evidence and report normalization rejected
   or unsupported, rather than inventing a label.

## Exact normalized contract

All listed keys are required, except top-level `evidence_context`, `context_binding` and provenance
`raw_sources`. All modeled objects reject unknown properties. The opaque
`evidence_context` object is the sole deliberate exception: its keys are checked
separately by the existing full `evidence-v1.schema.json` contract.

- Top: `version` = 1; `provenance`; `direction` = `forward|reverse`;
  `socket_id`; `start_s`; `end_s`; `expected_route`; `route`; `socket`; `flows`;
  `benchmark`; optional `evidence_context`.
- Provenance: strings `kernel`, `ss`, `ip`, `benchmark`, `association_method`;
  `parser_profile` = `linux-normalized-v1`; optional `raw_sources` as above.
- Route: `socket_id`, `direction`, `start_s`, `end_s`, `device`.
- Socket: `socket_id`, `direction`, `start_s`, `end_s`, boolean `negotiated`,
  boolean `fallback`.
- Flows: zero to two objects, each with `id`, `parent_socket`, `direction`,
  `start_s`, `end_s`, `leg` = `a|b`, `expected_device`, `device`,
  `expected_address_class`, `address_class`, `role` = `active|backup|unexpected`,
  `state` = `ESTAB`, `start_bytes`, `end_bytes`, boolean `reset`.
- Benchmark: `socket_id`, `direction`, `start_s`, `end_s`, nullable integer
  `delivered_bytes`, nullable number `loaded_rtt_ms` (loaded p95, milliseconds).

Labels are 1–128 characters; provenance strings are 1–2048. Excerpt commands are
1–2048 and outputs 1–16384 characters. Times are finite numbers in [0, 10^12]
seconds, counters nullable integers in [0, 2^53−1], loaded RTT nullable numbers in
[0, 86400000] ms. These are serialization bounds, not physical plausibility claims.

Use one aligned monotonic clock and a positive interval (`end_s > start_s`). Every
route/socket/flow/benchmark section must match the top-level socket, direction and
exact start/end interval; subflows use `parent_socket` for the socket identity.
Identity and timing comparisons require semantic validation, not just JSON Schema.
Normal fixtures use identical intervals everywhere. `stale.json` intentionally
violates that invariant in one subflow to test incomplete mapping, not freshness
inferred from wall-clock age. Keep reverse evidence independent: change all direction
fields only when the producer actually observed the opposite payload direction;
never reuse measured forward counters by relabeling them reverse.

### Counter semantics are a producer obligation

Flow counters represent **useful payload acknowledged at the sender or received at
the receiver in the stated payload direction on the actual benchmark socket**.
Document which perspective, unique-byte accounting method and counter epoch were
used. They are not interface aggregates, packet totals, server-tunnel wire meters,
retransmitted/reinjected bytes counted twice, or unrelated concurrent sockets.
**ss alone cannot guarantee these semantics** or application association. Producer
provenance must explain how its version-specific fields and independent benchmark
instrumentation establish them; if unavailable or unverified, use null counters.
Do not apportion a whole-socket total among legs to fabricate progress. Benchmark
`delivered_bytes` is independently reported application delivery, not a presumed
sum of subflow deltas. Set `reset` for resets/wrap/replacement; preserve decreasing
counters and failed/idle/backup observations. Zero progress is not missing, and
negotiation or an established backup is not useful aggregation.

## Rejection, incompleteness, and v1 context handoff

Malformed JSON, unsupported/missing contract version or parser profile, null route
labels, extra keys, invalid types, negative or out-of-bound values are **rejected**
input. Schema-valid mismatched identity/windows, duplicate flow identity/leg, null
required measurement values or missing external context are **incomplete** mapping;
no full evidence document should be invented. Reset/decreasing counters remain
visible and cannot establish bond proof. Wrong egress and fallback are observations,
not parser failures. A complete translation is still not an acceptance PASS.

Full v1 evidence is supplied as the optional `evidence_context` object inside the
input file. There is no separate context flag. It must validate against `evidence-v1.schema.json` and match
the selected run's direction, socket interval and scope. The capture schema checks
only that this optional field is an object. The translator must validate its actual
contents separately. Capture-only input without this context remains incomplete.
The producer must also supply `context_binding` with `socket_id` and
`evidence_sha256`, attesting that this actual socket belongs to the supplied run,
workload, endpoints, tunnel and accounting scope. The digest covers the **entire
unmodified context**, serialized as Python `json.dumps(context, sort_keys=True,
separators=(',', ':'), ensure_ascii=True, allow_nan=False)` encoded as ASCII and
hashed with SHA-256 (`context_digest()` implements this). Missing binding, a different
socket, or any changed context value produces incomplete. This is a producer
attestation, not cryptographic authentication or independent validation of ledgers;
normalization review must verify the association rather than hash unrelated data.

Only supported socket/route/subflow observations, independently measured delivery
and loaded RTT can be mapped. Do **not** synthesize quote revisions, pricing,
wire bytes, meter bytes, buyer/seller ledgers, refunds, authorization, capacity,
headroom, topology independence, paired blocks/sessions or resilience/failure
experiments from ss/ip output. These require their own provenance in the supplied
v1 context. Even a synthetic complete context is a test of handoff only, not actual
capture or settlement evidence.

## Offline replay commands and outcomes

From the repository root (Python 3.10+, jsonschema, pytest and coverage):

```sh
python experiments/virtual-transports/capture_to_evidence.py experiments/virtual-transports/captures/active.json
PYTHONPATH=experiments/virtual-transports python -m pytest experiments/virtual-transports/tests/test_capture.py -q
PYTHONPATH=experiments/virtual-transports python -m coverage run --branch --source=experiments/virtual-transports -m pytest experiments/virtual-transports/tests -q
python -m coverage report -m --include='*/capture_to_evidence.py,*/bond_doctor.py,*/build_fixtures.py' --fail-under=100
```

The first command deliberately exits **1/incomplete**, because the authored fixture
contains no payment/identity context. For a separately reviewed single-run complete
context, place it in `evidence_context`, then run:

```sh
python experiments/virtual-transports/capture_to_evidence.py <normalized-with-context.json> --evidence-out <derived-evidence.json>
python experiments/virtual-transports/bond_doctor.py <derived-evidence.json>
```

Translator exit **0/complete** means schema-valid translation, never acceptance;
**1/incomplete** means semantically unavailable evidence; **2/rejected** means invalid
input, unsupported format, I/O or argument error. Incomplete/rejected never writes an
evidence file (a pre-existing output is not removed; inspect status, not file existence).
Raw input is bounded to 1 MiB; duplicate keys, non-finite numbers and malformed UTF-8
are rejected. Overwriting the input path is refused. The stdout envelope preserves
`raw_sha256` for the exact normalized input bytes. The separately supplied original
archive reference in v1 `raw_artifact` is preserved, not replaced by a derivative
hash. Archive the envelope, source and derived document together; the digest is
provenance, not authentication. Non-finite computed rates are rejected, and output
JSON serialization disallows non-finite numbers.
API `translate()` does not read or hash files; its caller must preserve raw provenance.

## Fixture inventory

Every file below is synthetic, has no `evidence_context`, and uses sanitized labels.
All except `malformed.json` satisfy the structural schema; some intentionally fail
semantic mapping or downstream proof.

| File | Mutation relative to active |
| --- | --- |
| `active.json` | Both legs active with modeled direction-specific useful progress. |
| `fallback.json` | Negotiation false and fallback true. |
| `idle.json` | Leg b has zero payload progress. |
| `backup.json` | Leg b marked backup despite modeled counters. |
| `wrong-route.json` | Observed route device differs from expected. |
| `unassociated.json` | Leg b belongs to a different parent socket. |
| `stale.json` | Leg b observation interval is 80–90, not 100–110. |
| `reverse.json` | All direction fields reverse; independently modeled reverse provenance. |
| `missing-counters.json` | Leg b counter endpoints null, never zero-filled. |
| `reset.json` | Leg b decreasing counter and explicit reset. |
| `duplicate.json` | Second entry duplicates first identity and leg. |
| `format-variation.json` | Same JSON value as active, compact sorted-key serialization. |
| `malformed.json` | Deliberately invalid JSON, must be rejected before mapping. |

Optional excerpts illustrate source roles only; they are not parsed or authoritative
for mutations. The normalized fields carry each fixture's intended observation.
Offline tests may attach an explicitly synthetic v1 context; public fixture files
must not silently gain one.
