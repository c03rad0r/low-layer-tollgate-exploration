# Checklist

Live tracker. `[~]` in progress, `[!]` blocked, `[x]` done. Move finished items
to the bottom with a date.

### [Relay economics](EXPERIMENTS.md#relay-economics) — [ADR 0028](docs/0028-relay-economics.md)

- [ ] E1 Compare funding, evidence, disputes and exclusion.
- [ ] E2 Exhaust one hop; measure refill and route policy.
- [ ] E3 Compare returning quotes, caches and class bands.
- [ ] E4 Reconcile holds, refunds and simulated voucher resale.
- [ ] E5 Capture class visibility; test allowed subflows separately.
- [ ] E6 Rotate identities independently; reconcile remaining credit.
- [ ] Paper: cite mechanisms from ADR 0028 alongside results, trust assumptions and limitations.

## Portable radio profiles — planned, NOT RUN

[Experiment criteria](EXPERIMENTS.md#portable-radio-profiles) · [Adapter decision](docs/0027-radio-independent-transport-adapters.md). These extend, not replace, the matched accounting replay.

- [ ] RF0.1–0.2: pin Seeed firmware and host versions; map frame boundaries, counters and pre-TX enforcement.
- [ ] RF0.3: pin independent IEEE 802.15.4 implementation and byte-exact vectors for both bindings.
- [ ] RF0.4: evaluate relay-verifiable authentication and replay handling; assess COSE_Mac0 only if needed.
- [ ] RF0.5: publish workload fit and grant budgets; compare unchanged accounting and reject unsupported meters across both adapters.
- [ ] RF1.1–1.2: with sourced traces and eligible profiles, replay half-duplex traffic, renewal, fragment retries and queue limits.
- [!] RF1.3: firmware build requires approved changes and pinned toolchain.
- [!] RF1.4: physical validation requires separate authorization, devices and matched controls.

## Mesh transit vs radio frames — bounded offline subset corrected; physical NOT RUN

[Remaining experiment plan](EXPERIMENTS.md) · [Service decision](docs/0026-mesh-vs-radio-service.md). Operator authorized local synthetic implementation only. [Combined raw closeout and merge SHAs](results/RF-closeout-2026-12-30.md): 526 tests +14 subtests, new/changed 392/392 lines and 168/168 branches (100% each); combined RF/VT 1117/1117 and 456/456. Logical tariff corrected to acceptance debit, with cancellation refund. No physical/service eligibility or production acceptance.

- [x] RF0 offline classification: [ledger](experiments/radio/README.md), [raw results](results/RF0-2026-12-30.md); 459 tests + 14 subtests, new 47/47 lines and 16/16 branches. Invalid legacy token shape serialized; B1 single-frame NO FIT; actual B0/B2/fragmented profiles INSUFFICIENT, not hardware acceptance.
- [!] RF0 physical eligibility: selected established outer encoding, PHY boundary, airtime and device resource measurements missing. No actual radio arm advanced.
- [x] RF1 justified abstract offline credit oracle: [contract](experiments/radio/rf1-accounting.md), [raw results](results/RF1-2026-12-30.md); 482 tests + 14 subtests, new 137/137 lines and 58/58 branches. Trusted labels/checkpoints/mock settlement only, separate tariffs/TX/reception/settlement.
- [x] RF1 corrective matched file-only replay (2026-12-30): [raw corrective record](results/RF1-matched-correction-2026-12-30.md), executed independent unpaid control and all three tariffs on identical 24 slots. 72 paid checkpoints / 828 suffix comparisons; new 83/83 lines, 38/38 branches; full regression 529 tests +14 subtests, RF/VT 1200/1200 lines and 494/494 branches. Original RF1/closeout records retained; prior completion did not include this matched control or all-tariff checkpoint matrix. No exhaustive transition/durability claim.
- [!] RF1 actual matched RF arms, durable process/power cuts, authenticated recovery/key lifecycle and live settlement costs blocked by unsupported outer profiles/device evidence; NOT RUN.
- [x] RF2 justified offline allocation comparison: direct/pooled/customer tabs, distinct scopes, independent exhaustion and retry/refund obligation; [raw results and limits](results/RF2-2026-12-30.md). 496 tests + 14 subtests, new 63/63 lines and 32/32 branches.
- [!] RF2 actual purchasing, liability backing, four counters, authenticated quote/header/linkability and physical reroute/recovery blocked on established profiles and actual RF1; no longer chains.
- [x] RF3 justified offline trusted quote/cap oracle: [raw results and limits](results/RF3-2026-12-30.md); stale/unknown/exhausted/unauthorized offers, retry ceiling, zero-delivery and predicted/actual cost. 516 tests + 14 subtests, new 59/59 lines and 26/26 branches.
- [!] RF3 temporal/empirical benefit and RF3b bonding remain blocked by measured RF1 costs and VT-01 directional subflow progress. Fixed policy retained; no steering.
- [x] VT-04 justified synthetic receipt/expiry/mock payout oracle: [raw evidence and remaining VT inspection](results/VT04-2026-12-30.md); 526 tests + 14 subtests, new 84/84 lines and 36/36 branches. Not conditional ecash, cryptographic receipt or path proof.
- [!] VT-04 actual condition enforcement/controlled chain, VT-05 independent alternate paths and VT-06 measured capacity calibration blocked. P/Q/R/S not duplicated; physical RF/VT NOT RUN.

## Priced virtual transports — offline capture landed (2026-12-29)

- [x] P0–P5 landed in [PR #6](https://github.com/c03rad0r/low-layer-tollgate-exploration/pull/6),
      canonical master verified at `5c6ef355d8444b0e09047a0443ae5bae05098887`.
      [Recorded local evidence](results/VT-offline-2026-12-29.md) is not hardware acceptance.
- [x] Q0: canonical default `master` verified; isolated worktree; fork-only `162ebfd` and existing worktrees preserved.
- [x] Q1: [capture contract/runbook](experiments/virtual-transports/capture-runbook.md) and sanitized authored fixtures landed; normalized JSON only, arbitrary raw Linux parsing unsupported.
- [x] Q2: offline translator with strict attribution and truthful incomplete/rejected outcomes landed.
- [x] Q3: canonical merged tree rerun: 98 offline tests; adapter 106/106 statements and
      52/52 branch destinations; all production modules 288/288 statements and 106/106 branches.
      Existing sidecar 194 tests + 14 subtests pass. No new executable logic.
- [x] Q4: [PR #7](https://github.com/c03rad0r/low-layer-tollgate-exploration/pull/7)
      merged by `c03rad0r` at 2026-12-29T19:21:18Z; canonical inclusion verified at
      `ef174bf7878673bdb696dcd275777a33a88d10a5`. No recorded reviews/checks: not a CI or approval claim.
      Agent did not merge or bypass protections. Historical blocker superseded by
      [merged-tree verification](results/VT-q-landing-2026-12-29.md);
      [original capture replay evidence](results/VT-capture-2026-12-29.md) retained.
- [x] R1 (after Q0–Q4): bounded [saved-source importer](experiments/virtual-transports/raw-import-runbook.md), pinned route-get/iperf JSON only; independently supplied socket observations, no generic ss parsing. [Semantic revalidation](results/VT-r1-2026-12-29.md): 156 tests; importer 94/94 executable lines and 32/32 branch destinations; sidecar 194 + 14 subtests. Route lookup is prediction only; independent per-flow observations required.
- [x] R1 landing: human `c03rad0r` merged [PR #9](https://github.com/c03rad0r/low-layer-tollgate-exploration/pull/9) at `ab216b12b74dd0876d07666526784e4665dc097f`, including `b8e1d2fe29a96d3f17ec30269cbdc8a45ee12bcd`. Parent canonical verification: 156 tests, 382/382 statements and 138/138 branches. No recorded reviews; no approval/CI claim. [Integration evidence](results/VT-r3-2026-12-29.md).
- Further raw parsing and availability/outage analysis were deferred within Q0–Q4.
- [x] R3 landed (PR #11, `0d7600c`): additive synthetic availability/outage replay, unknown time,
      sustained recovery, independent/common faults and static-backup comparisons.
      [Updated evidence](results/VT-r3-2026-12-29.md): combined R1 + R3 178 offline tests,
      473/473 production statements and 186/186 branches; new R3 logic 91/91 and 48/48.
      Existing sidecar 194 tests + 14 subtests. No SLA or hardware pass.
- [!] B1: VT-01, VT-02, VT-03 **NOT RUN**; physical bench/PRTA acceptance, payments,
      fleet Grafana deployment and automatic steering not performed.
- Fork-only `162ebfd` remains excluded; prior experiments are not superseded.

## R4 — VT-06 synthetic tariff replay (2026-12-29)

- [x] Local implementation/tests: finite fixed versus bounded published spare-capacity
      discounts; immutable accepted quotes; budget, latency, floor and reserve caps.
      [Evidence](results/VT-r4-2026-12-29.md) recorded before this summary.
      New module 91/91 executable statements and 34/34 branch destinations (100% each);
      125 offline tests; existing sidecar 194 tests + 14 subtests pass.
- [x] R4 merged and verified on master (PR #12, `e06089a`).
- [x] R5 offline closeout through R4; [landing record](EXPERIMENTS.md#offline-milestones).
- Hardware calibration/live pricing/payments remain **NOT RUN**.

## S1–S2 — offline VT-02 preparation (2026-12-29)

- [x] S1 bounded synthetic file-only send/arrival contract and deadline replay;
      identical sends for baseline/stalled stream, unknown/truncated observation,
      duplicate/reorder, censored delivery gaps and sampled sustained recovery.
- [x] S2 [future decision runbook](experiments/virtual-transports/vt02-decision-runbook.md)
      and deterministic contract/unit/CLI tests. [Raw local evidence](results/VT-s1-s2-2026-12-29.md):
      244 offline tests; new replay 126/126 lines and 62/62 branches (100% each);
      existing sidecar 194 tests + 14 subtests. Not a CI or real transport claim.
- [x] S1–S2 landed and verified on canonical master (PR #13, `d1c9b093c9c54580bbd2b52fad7531ffef06986b`).
- VT-01/02/03 physical work remains **NOT RUN**; no sockets, relay, payment,
  routing, identity or deployed-artifact changes. P/Q/R are not reimplemented.

## Phase 0 — seams

- [x] Create repo, `AGENTS.md`, docs skeleton
- [x] **Exp A** — counter boundary: source inspection + fleet sample
      (`results/A-2026-11-03-counter-boundary.md`)
- [x] **Exp B** — ACL reload latency (host-b, 3 runs, 756–984 ms)
      (`results/B-2026-11-03-acl-latency.md`)
- [!] **Exp E** — captive-portal bypass: needs an Ethernet-transport lab pair
      (fleet has UDP+TCP only)
- [x] Write `docs/0007-current-enforcement.md`
- [x] Update roadmap if A/B/E change anything
- [x] **Exp E (nft half)** — `netdev` gate on `0x2121` + MAC set, on `veth`
      (`results/E-nft-2026-11-03.md`, `harness/ethernet-lab/`)
- [ ] Packet-capture confirmation of A on the lab Ethernet pair (Phase 2)

## Phase 1 — sidecar

- [x] Gate interface spec: `admit / deny / meter / pause / evict`
      (`docs/0008-gate-interface.md`)
- [x] `tollgate-fips` control-socket client (`fipsctl` plus raw `set_forwarding`)
- [x] Metering arithmetic + unit tests (135 tests across meter/session/journal/exposure/payment/controller/settlement/vault/frame-gate/drain, `sidecar/tests/`)
- [x] Live meter smoke test on `host-b`
      (`results/S-2026-11-03-sidecar-meter.md`)
- [x] **Exp C** — cut and re-admit cost (`results/C-2026-11-03-cut-readmit.md`);
      n=4: bare reconnect 6.5–6.9 s, durable re-admit 2.7–2.9 s; no mint
- [x] **Exp H** — ACL-deny re-parenting (`results/H-2026-11-03-reparent.md`);
      109 ms re-parent, routing recovered, parent choice sticky
- [x] Durable eviction: deny → wait for ACL → disconnect (Exp C)
- [x] Pause via patched `set_forwarding` (`control.py`, 5 tests; validated
      against the PB seller container)
- [x] Seller controller: session state → pause/resume/evict + meter
      (`controller.py`, 8 tests; `results/CTRL-2026-11-03-seller-controller.md`)
- [x] Two-node Exp C lab and three-node Exp H triangle (`harness/exp-c`, `harness/exp-h`)
- [x] Buyer-exhausts demo with real offline ecash
      (`results/DEMO-2026-11-03-buyer-exhausts.md`): unpaid 14,274 B for 0 msat,
      durable evict, prepaid re-admit ≈1.75 s
- [x] `spec-drafts/04-pause-and-renewal.md` cites C's numbers

## Phase 2 — transports

- [x] `experiments/01-tcp` — cut/re-admit over TCP done, n=4
      (`results/01-tcp-2026-11-03.md`); bare reconnect 7.7–7.9 s,
      re-admit 2.8–3.6 s; payment/beacon pending
- [x] `experiments/03-ethernet` — discovery, metering, admission and pause
      (`results/01-ethernet-2026-11-03.md`, `results/PE-2026-11-03-pause-ethernet.md`)
- [ ] `experiments/04-ble`
- [ ] `experiments/02-tor`
- [ ] Shared acceptance test: same log, counters reconcile

## Phase 3 — mint + journal

- [x] Local test mint: Nutshell 0.21.0 + FakeWallet (`harness/mint/`)
- [x] Durable nullifier journal, fsync before credit
      (`sidecar/tollgate_fips/journal.py`, 13 journal tests; `docs/0009`)
- [~] P2PK-to-seller path: real lock verified offline in `harness/mint/`;
      not yet wired to `PaymentGate`
- [x] Exposure cap core (`sidecar/tollgate_fips/exposure.py`, 10 tests; `docs/0010`)
- [x] Payment gate ordering: verifier → exposure → journal
      (`sidecar/tollgate_fips/payment.py`, 8 tests; `docs/0011`)
- [x] Settlement: redeem → SETTLED → release, crash recovery from the token
      vault (`settlement.py`, `vault.py`, 17 tests, `results/SETTLE-2026-11-03-redeem.md`)
- [x] Batch settlement: 4 tokens in one swap, 1 sat vs ~4 (`results/BATCH-2026-11-03.md`)
- [x] Background timer that drains `vault.pending()`
      (`drain.py`, 5 tests, `results/DRAIN-2026-11-03-daemon.md`)
- [x] Dead-letter after `max_attempts` + `health()` (last pass/success/error,
      pending/dead counts) and `requeue`
      (`drain.py`, `vault.py`, 8+10 tests, `results/DEADLETTER-2026-11-03.md`)
- [~] **Exp F** — offline verification + durable replay refusal pass
      (`results/F-2026-11-03-offline-verify.md`); FIPS session continuity pending
- [x] **Exp G** — keyset `final_expiry` (`results/G-2026-11-03-final-expiry.md`):
      predicate rejects inside the window; Nutshell still accepts a spend after expiry
- [ ] Draft `spec-drafts/05-payer-binding.md`

## Phase 4 — FIPS patches

- [x] (a) runtime admission mutation (`results/A2-2026-11-03-runtime-admission.md`)
- [x] (b) per-peer forwarding role — local patch + lab pass
      (`0001-per-peer-forwarding.patch` in the private patches repo,
      `PB-2026-11-03-per-peer-forwarding.md`)
- [x] `drop_policy_blocked_{packets,bytes}` + `fipsctl set-forwarding`
- [x] Multi-peer isolation: block A at B; C→D, A→B and the A–B link unaffected;
      drops filed under A only, n=3 (`results/MP-2026-11-03-multi-peer-isolation.md`)
- [x] (c) price in `link_cost` with hysteresis
      (`results/PRICE-2026-11-03-local-cost.md`; 351–513 ms soft switch, 3/3)
- [ ] **Exp D** — refused-initiator cost
- [x] Re-run with (b): pause with real payment, no disconnect
      (`results/PD-2026-11-03-pause-payment.md`)
- [x] Repeat capstone: 3/3 UDP and 3/3 TCP, link preserved every run
      (`harness/pause/repeat-pay-demo.sh`, `harness/pause-tcp/`)
- [x] Private patches repo marks every patch unmerged; patch (b) added
- [x] Prepare Signal write-up (private patches repo, `SIGNAL-DRAFT.md`; not sent)

## Phase 5 — spec PRs

- [x] Draft text for P1–P5 (`spec-drafts/01`–`04`, `06`)
- [x] `spec-drafts/README.md` maps titles, branches and evidence
- [x] P1 endpoint advertisement + port removal → TIP-08, PR #51
      (`tip/08-endpoint-advertisement`)
- [x] P2 scope → TIP-09, PR #52 (`tip/09-session-scope`)
- [x] P3 wire-byte metering → TIP-10, PR #53 (`tip/10-wire-byte-metering`)
- [x] P4 pause and renewal → TIP-11, PR #54 (`tip/11-pause-renewal`)
- [x] P5 frame gate → `ETH-01`, PR #55 (`eth/01-frame-gate`; medium spec,
      matching `WIFI-01`)
- [x] No PR opened without explicit operator approval
- [x] Each cites experiment IDs in the PR body and the TIP text
- [x] No README index change in any PR, to avoid cross-PR conflicts
- [x] Patches split into the private `low-layer-tollgate-patches` repo;
      `patches/` removed from this repo's history
- [x] Repo published; PRs #51–#55 link the public result files
- [x] Amperstrand and felixfelix-bot invited (`write`; GitHub does not allow
      `admin`/`maintain` on personal-account repos)

## Phase 6 — channels

- [ ] `cdk-spilman` behind the gate interface
- [ ] **Exp J** — cross-mint **time-to-pay** (buyer-side, not admission)
- [x] Treasury-path decision: swaps stay off the gate path
      (`docs/0018-treasury-plane.md`)

## Phase 7 — frame gate

- [x] nft `netdev` chain + MAC set — correctness on `veth`
      (`results/E-nft-2026-11-03.md`)
- [x] **Exp E2** — nft `netdev` lossless at 1k/10k/~99k pps; CPU inconclusive
      (`results/E2-2026-11-03-frame-gate-throughput.md`)
- [ ] **Exp E3** association-only bypass (needs a real AP)
- [x] **Exp E4** nft vs tc/BPF — per-MAC, identical effect; nft is the
      smallest (`results/E4-2026-11-03-per-mac-token-bucket.md`)
- [x] `FrameGate` module over nft: install/uninstall, block/unblock,
      authorise, bucket reset, `status()`/`buckets()`
      (`frame_gate.py`, 11 tests, `results/FRAMEGATE-2026-11-03-module.md`)
- [x] Module demo on real nftables 1.0.9: rate limit, block/unblock, allow-list
      (`harness/ethernet-lab/run-frame-gate-demo.sh`)
- [x] Wire `FrameGate.block`/`unblock` into `SellerController` after a
      durable eviction, with `unblock_frame()` on re-admission
      (5 controller tests)
- [ ] Wire the `ndsctl` half when the AP result exists
- [x] Draft `spec-drafts/06-frame-gate.md` (P5; opened as `ETH-01`, PR #55)
- [ ] **Exp E** — `ndsctl` deauth vs `0x2121` (needs a real AP)

## Phase 8 — balloon decision experiments

Plan and per-experiment checkboxes: `docs/0019-balloon-decision-experiments.md`.

- [~] D1 forwarding surface — BYPASS and SELECTOR complete; L2 is effective
      only at a verified cut vertex (BYPASS n=3); L0 allow-list needs an
      out-of-band rebind path (SELECTOR n=3). Deliberate E laundering and
      actual MAC spoof/roaming follow.
- [~] D2 key model — per-balloon compressed P2PK key validated offline;
      shared acceptors both credit, one loses on redemption (TWOKEY). More
      token samples and fleet sync remain.
- [~] D3 offline policy — correct crash ordering 0/20 double credit;
      expiry guard vs permissive mint; 30 s outage settles exactly
      (CRASH/EXPIRY/OUTAGE). Long outages, rotation and power cut remain.
- [~] D4 R2 vs R3 — R2 fits multi-minute contacts in the 255 B/30% loss
      model; use npub accounts rather than a short link deadline
      (LORA/INTERMITTENT). Actual RF/Wirehair scheduler remains.
- [x] D5 FIPS implementation — initial service gates at the full Rust ground
      daemon; current microfips is leaf-only, balloon-router cost is external.
- [x] E-INTERMITTENT — 60 s model evicted after deadline/grace; 7,200 s
      account survives; link ids change (n=1 per model)
- [x] E-BIND — FIPS source maps to npub; cross-peer token replay refused
- [x] Decisions D1–D5 and evidence links recorded in `docs/0019`

Remaining follow-ups: varied token/expiry series, long outage windows,
transit-laundering, MAC spoof/rebind, hardware LR2021/Wirehair runs, and
on-device flash/power-loss tests.

## Phase 9 — production readiness

Full plan: `docs/0020-balloon-production-readiness.md`; API notes:
`docs/0021-npub-prepaid-accounts.md`.

- [x] Narrow deployment contract: single app-relay or verified cut vertex,
      no per-balloon fleet key and no L0-selector authorization
- [x] Durable npub prepaid account (`account.py`): DECIMAL credit/use,
      dormant/contact-gap state, renewal, explicit eviction
- [x] Offline one-of-one P2PK admission (`nut11.py`): compressed seller key,
      no refund/locktime/multisig/unknown extension or sig-all
- [x] Bounded-record CRC append-only journal (`appendlog.py`): torn-tail
      handling, reopen, compaction, single-key latest pending
- [x] Cross-process account/payment demo (`harness/exp-account/account_demo.py`)
- [x] Host result (`results/ACCOUNT-2026-11-10-production-prototype.md`), 174 tests)
- [ ] Choose controller/router/service and write OFFER/PAY/ACK/status wire schemas
- [ ] Bind offline verification + reservation into one actual relay's accepted
      PAY handler; enforce balance on every forwarded/served request
- [ ] Use exact chargeable-frame metering (exclude policy drops).
- [ ] Resolve key lifecycle, durable key/offers, account read/write across OS
      reboot and initial clock expiry selection
- [ ] Real-mint reclaim vectors, keyset rotation and stale-keyset recovery
- [ ] End-to-end payer binding through an intermediate relay
- [ ] Embedded bounded storage: compaction cost/wear, corruption limits,
      multi-writer policy, and keyset exposure/cap controls
- [ ] Full process + flash power-cut at reserve / redeem / SETTLED
- [ ] Device HIL timing/RAM and actual LR2021/Wirehair contact-window timings
- [ ] Full multi-pass soak, seller restart, mint outage/reconnect and dead-letter
- [ ] Provisioning, signed release, signed rollback, kill switch, operator
      recovery runbook, monitored exposure/alarm expiry
- [ ] Pilot one mint, one relay, conservative capped exposure; publish evidence
      and review before scaling

## Phase 10 — application-relay integration

Plan: `docs/0022-app-relay-integration.md`.

- [x] Adapt the CRC journal to `PaymentGate` via `CrcNullifierJournal`.
- [x] `AppRelayController`: reserve verified money before credit; unrevised
      per-peer usage/top-up and `grace` exhaustion enforcement.
- [x] Support account restart and dormant resumption on new authenticated links.
- [x] Cross-presenter replay refusal and pending accounting; 185 tests.
- [x] Request-path demo (`harness/exp-account/relay_demo.py`).
- [ ] Replace demo verifier with real cached-key DLEQ + NUT-11 verification.
- [ ] FIPS-native event/input binding for authenticated peer and link id.
- [ ] Wire schemas and typed rejected/ACK/error outcomes for relay and account.
- [ ] Correct service-specific FMP-byte boundaries and no billing for policy drops.
- [ ] Batch/reconcile settlement from the CRC-backed vault; preserve redeem→settle recovery.
- [ ] Enforce production caps on offline balances/accounts/requests/log size.
- [ ] Balloon-fresh relay-controller integration and router/ADR reconciliation.
- [ ] Live traffic acceptance, power-cut, LR2021/Wirehair, release operations.

## Phase 11 — live FIPS application service

Result: `results/FIPS-APPLICATION-2026-11-11-account-payment-binding.md`, checklist
`docs/0023-live-fips-application.md`.

- [x] UDP application handler + internal request/response envelope.
- [x] Resolve each source datagram through daemon `show peers` (npub + link).
- [x] Two real FIPS peers pay and forward independently; cross-peer replay
      produces `reservation_in_flight`.
- [x] Exhaustion's following request blocked with no charge; valid renewal
      resumes, explicit dormant event retains credit (2,000 → 1,990).
- [x] Test application resolver/handler; total sidecar regression 194 tests.
- [ ] Derive `link_down`/rebind automatically from actual peer lifecycle changes,
      instead of feeding an explicit link_down request in the harness.
- [ ] Adapter to actual `cashuB` DLEQ proofs with no-reclaim NUT-11 issuance
      and mint/keyset allow-list (currently structural/verifier-lab only).
- [ ] Real service-specific frame class/boundaries and policy-drop subtraction.
- [ ] Full settlement through this online FIPS handler, with exposure release
      only after confirmed redeem and visible failed/dead-letter state.
- [ ] Wire balloon-fresh service mux / actual forwarding caller.
- [ ] MCU hardware, RF timing, power-loss, key rotation/provisioning and release gates.

## Cross-cutting

- [ ] Every result file has version, rev, commands, raw output
- [ ] `df -h` on any fleet node before writing
- [ ] No mainnet funds
- [ ] `CHECKLIST.md` updated in the same commit as the work

## Open questions

- [ ] Q1 baseline FIPS version: fleet 0.5.3 vs local 0.6.0-dev build
- [ ] Q2 local mint image: ours or reuse
- [ ] Q3 BLE hardware on any fleet node
- [ ] Q4 default exposure cap for link sessions

## VT R2 — bench preparation (2026-12-29)

- [x] R2 implementation and local file-only replay: deterministic four-mode template,
      profiles/directions, paired order, workload, separate faults, naming,
      stop/cleanup and capability checklist. [Evidence](results/VT-r2-2026-12-29.md):
      111 offline tests; new logic 35/35 statements and 6/6 branch destinations;
      existing sidecar 194 tests + 14 subtests. No target execution.
- [x] R2 merged and verified on master (PR #10, `d2f8e91`).
- [ ] Hardware capability and VT-01 acceptance NOT RUN; bench/authorization gate
      unchanged.
