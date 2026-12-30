# 0027 — Keep TollGate accounting independent of radio framing

**Decision for experiments.** Use the Seeed nRF54L15/LR2021 Zephyr direct-FLRC bridge as a reference adapter, not a required chip, firmware or payment format. Test portability with a distinct IEEE 802.15.4 implementation (candidate: Zephyr on nRF52840). Changing the host MCU while retaining the same transceiver and framing tests a port, not radio independence. Neither paid adapter is validated.

## Boundary

[ADR 0026](0026-mesh-vs-radio-service.md) distinguishes mesh transit from selling a local retransmission. For the latter, keep the payload opaque and separate three responsibilities:

| Owner | Contract |
|---|---|
| TollGate service | Bind accepted terms to seller, service, authenticated session, unit, validity, retry ceiling and spending cap. Own grant state, idempotent admission, reservations, debits, releases, refunds, recovery and settlement. |
| Link adapter | Declare version, payload boundaries, authentication and replay support, fragmentation, ACK/retry semantics, queue limits, duplex constraints, renewal access and attributable counters. Enforce admission before outbound submission. Map fragments, retries, drops and receipts to the logical service event. |
| Local buyer policy | Choose among eligible offers using credit, delivered cost and measured quality, subject to [ADR 0025](0025-priced-virtual-transports.md). A radio adapter is not automatically an IP path or MPTCP subflow. |

Before accepting a quote, match its requested meter and limits against supported capabilities. A passive observer cannot sell enforced admission. If firmware hides retries or airtime, refuse that tariff. An independently enforceable logical-frame offer needs explicit buyer acceptance; never substitute it silently. Do not equate queue submission with an RF attempt, an ACK with end delivery, or admission with redemption.

## What can vary

Payment may arrive on a bounded outer control lane or another authorized channel. Preserve renewal at zero credit. Evaluate prepaid grants (B2) before assuming every fragment carries a proof. Use authenticated link context only if the relay can verify it without FIPS. Otherwise evaluate an established envelope; neither a bare grant ID nor an inner peer identity suffices. Session establishment, replay persistence and key rotation need separate evidence.

Each link can have a different frame layout, packet limit and control schedule. A gateway terminates one binding and re-encapsulates for the next. Shared software neither makes incompatible radios communicate directly nor transfers a customer's balance between sellers.

## Acceptance and consequences

Run the [portable profile comparisons](../EXPERIMENTS.md#portable-radio-profiles) against two independently sourced bindings. Keep the accounting implementation unchanged. Under identical logical terms and service outcomes, require equal net charges despite different fragmentation and retries. Under resource billing reconcile each adapter's independently observed units instead; charges may differ. Reject unsupported meters and unexplained discrepancies. If only one binding is evidenced, report that profile alone, not portability.

This adds adapter-specific tests and capability checks but avoids hard-coding one radio's packet size, timing or security assumptions into the service. Software conformance is not physical interoperability, radio permission or production acceptance.
