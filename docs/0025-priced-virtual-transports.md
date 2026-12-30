# ADR — Price and bond virtual links below FIPS

**Status:** Baseline selected by the operator; offline preparation through S1–S2 [landed](../EXPERIMENTS.md#offline-milestones) (not hardware validated). See [ADR 0026](0026-mesh-vs-radio-service.md) for the separate mesh and radio services. Number verified free on canonical base `92a1329`. Validation: VT-01 through VT-06 in [EXPERIMENTS.md](../EXPERIMENTS.md). This decision sets ownership and scope; it does not claim that a paid physical bond has been validated.

## Radio adapter boundary

Under [ADR 0027](0027-radio-independent-transport-adapters.md), policy consumes a fresh service offer, supported meter, authorized balance and observed link quality, not radio headers. Reject stale or unsupported offers and unauthorized substitutions. Keep RF attempts or airtime, directional FMP bytes and tunnel bytes separate. A priced link qualifies for MPTCP comparison only with compatible IP paths to common endpoints and evidence of actual directional subflow progress. Do not change FIPS identity or routing.

## Decision

TollGate advertises, prices, authorizes and meters a link or bond service at its declared boundary. The local multi-WAN controller chooses which eligible, buyer-authorized physical legs to use. MPTCP is the first candidate for combining compatible TCP paths to a common bonding endpoint. The resulting virtual transport presents one authenticated FIPS adjacency. FIPS alone selects the next hop using its normal tree coordinates, Bloom reachability and link-quality policy. Do not mix monetary prices into the tree or MMP quality cost; no global price map or separate market router is required.

Use measured quality and headroom for local steering; do not make high utilization a goal at the expense of queueing, reserve capacity or buyer value. Keep topology, product quotes and service measurements distinct. Fibre is the low marginal cost per byte example; constrained LoRa may carry a bounded control/emergency workload, subject to airtime and MTU, rather than a bulk stripe.

At each commercial boundary state what is being sold: directional FMP wire bytes for a FIPS-hop product, or an explicit server-side tunnel meter for a bonding product. Keep raw leg counters as telemetry unless an independently declared underlay tariff applies. A resilient product may later sell reserved backup availability for a time fee plus metered usage on activation; a normal article of transport cannot imply a resilience SLA. Freeze accepted prices and enforce buyer-approved bounds for substitutions.

An optional destination-receipt postage product belongs in the application and TollGate settlement above FIPS for the first trial. The recipient application knows whether it accepted the content; FIPS routes the traffic and MPTCP, if used, only carries an adjacency. A receipt does not prove which opaque hops carried data. No changes to core routing or wallet primitives are needed for the initial experiment.

## Alternatives and consequences

- **Inject money into FIPS link quality / deploy a separate market router:** rejected for the baseline. Buyer-specific tariffs and stale quotes would conflate economic policy with shared reachability. Revisit only if the physical mesh experiment demonstrates a concrete unmet need; start with observation via the FIPS control socket.
- **Flow balancing with mwan3:** useful for distributing multiple flows, including mixed TCP and UDP; not a single-flow speedup. Keep it as a comparison when applicable.
- **Native multipath across FIPS hops:** deferred. First prove an independent alternate path and useful benefit over failover in a diamond fixture. MPTCP inside a FIPS TCP transport does not provide overlay multipath by itself.
- **Carry FIPS UDP over MPTCP:** not assumed transparent. Require the early deadline/head-of-line kill test before any native adapter.

A faster A–B link can help A–B–C only when A–B limits useful end-to-end performance. A bond may pass resilience and fail speed; do not market it as passing both. Keep metrics available for the physical legs, the bond, and the FIPS adjacency independently. Keep private FIPS patches out of public repos; no FIPS upstream PRs/issues, no mainnet funds. Protocol work, if later requested, goes to `OpenTollGate/tollgate`.
