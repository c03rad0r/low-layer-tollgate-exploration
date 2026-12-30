# 0026 — Choose the gate by the service sold

**Decision for experiments, 2026-12-30.** Keep authenticated mesh transit and local radio retransmission as distinct products. Neither promises end delivery. The choice of radio payment representation is open. [RF0–RF3](../EXPERIMENTS.md#rf0-feasibility-sheet) have bounded offline models, not physical acceptance.

[ADR 0027](0027-radio-independent-transport-adapters.md) selects Seeed nRF54L15/LR2021 direct-FLRC as the first reference, not the service definition. Start with a host gate controlling the relay's actual outbound path. A later MCU gate must cover every transmission path and account for retries independently of the host. A two-endpoint link is not a paid relay. Compare against an unpaid store-and-forward relay and test a second radio family before claiming portable accounting.

| Decision | A: mesh transit | B: independent digital relay |
|---|---|---|
| Identity | Authenticated FIPS peer, scoped to the current session | Authenticated short-lived local link key, independent of FIPS |
| Admission | Require a paid forwarding grant; preserve local service and adjacency during pause | Receive a complete outer frame, validate and reserve before TX. Provide a separate bounded outer top-up service |
| Billing | Directional FMP wire bytes, quoted in bytes/msat | Compare accepted logical frames with capped outgoing attempts or airtime, one tariff at a time |
| Settlement | Record grant and usage independently of mint confirmation | Same separation, even for one proof per frame; offline risk belongs to the accepting seller |
| Topology | FIPS selects next hops | The relay controls only its transmitter; it cannot inspect encrypted inner control traffic or guarantee a particular mesh path |
| Price policy | Keep prices out of routing metrics | A local buyer can select eligible legs from fresh offers; no implicit upstream purchase or automatic bonding |

A key proves control, not payment. A captive portal is a checkout interface, not the enforcement point. [Ethernet filtering](0006-frame-gate.md) can restrict an attachment, but a MAC address or bare grant ID cannot authorize a portable balance. [Mesh forwarding](../results/PB-2026-11-03-per-peer-forwarding.md) and [pause/renewal](../results/PD-2026-11-03-pause-payment.md) motivate A; neither establishes in-band radio payment. The [application service](0023-live-fips-application.md) controls its own requests, not router transit.

**Radio hypothesis.** Try B2 (fixed prepaid increments, no radio change) if authenticated usage records preserve useful payload and amortize purchase cost. Compare B1 (complete locked proof on each frame) where supported and feasible; it need not pass for B2 to proceed. B2 adds persistent state and potential session linkability. Reject it if retries can duplicate credit, recovery loses balance or the measured tradeoff misses the workload limits. If neither fits, keep A for transit and decline the radio product rather than weakening verification.

A preloaded buyer need not have Internet. A connected seller can wait for redemption; an offline seller must bound exposure, maintain a [replay journal](0009-nullifier-journal.md) and recover the same grant after interruption. [Settlement](0014-settlement.md) is not proof of delivery. Use the [existing cap](0010-exposure-cap.md) and [vault](0015-token-vault.md) designs as starting points, not proof of embedded durability.

[ADR 0025](0025-priced-virtual-transports.md) still governs compatible bonded legs. Its server tunnel meter is not a proxy for either service above. Test multi-hop purchasing and local price policy independently after single-relay reconciliation. Revisit the boundary only with measured bypass, cost, recovery or availability evidence for the service actually promised.
