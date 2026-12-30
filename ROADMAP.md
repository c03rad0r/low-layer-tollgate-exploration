# Roadmap

Each phase has an exit criterion that is a *measurement*, not a feeling. If an
experiment invalidates an assumption, update `docs/` and this file in the same
commit.

## Virtual transport baseline — offline first

[EXPERIMENTS.md](EXPERIMENTS.md) and [ADR 0025](docs/0025-priced-virtual-transports.md)
set the current ownership boundary: local authorized transport selection below FIPS;
FIPS retains next-hop routing. Earlier price-in-link-cost experiments are historical,
not the adopted baseline. The [offline replay tool](experiments/virtual-transports/README.md)
and Q0–Q4 are landed (see CHECKLIST). R1 [saved-source parsing](experiments/virtual-transports/raw-import-runbook.md)
adds only pinned route-get/iperf JSON with independent normalized socket observations;
R1 landed by human merge of PR9 at `ab216b12b74dd0876d07666526784e4665dc097f`,
including `b8e1d2fe29a96d3f17ec30269cbdc8a45ee12bcd`; parent canonical validation passed
156 tests, 382/382 statements and 138/138 branches. No recorded reviews; no approval/CI claim.
[Semantic revalidation](results/VT-r1-2026-12-29.md): 156 offline tests,
importer 94/94 executable lines and 32/32 branch destinations. Route lookup is
prediction only; per-flow egress/progress needs independent observations.
This is not physical validation.
B1 requires authorized bench readiness;
no fleet, payment, FIPS or deployment changes are included. VT-02's early stream/datagram
kill test follows matched VT-01 bench baselines; VT-03–06 remain gated as in the tracker.

### R4 / VT-06 offline slice

The [finite synthetic tariff comparison](experiments/virtual-transports/tariff-replay.md)
is locally implemented/tested; [evidence](results/VT-r4-2026-12-29.md) reports
100% new line/branch coverage and existing suite results. Accepted quotes stay
immutable; only new synthetic quotes can receive bounded published discounts.
Reserve/latency/budget constraints remain hard limits, not price-derived capacity.
Human review, merge/default verification and physical calibration are pending.
This adds no live pricing, payments, controller or SLA, and closes no other R slice.

### R3 synthetic availability slice (2026-12-29)

Additive [availability replay](experiments/virtual-transports/availability-replay.md)
is implemented locally with strict synthetic contract, full/observed denominators,
unknown time and sustained/censored outage recovery. Single/static-backup and
independent/common-failure fixtures are compared without an SLA or combined speed
claim. [Updated evidence](results/VT-r3-2026-12-29.md): combined R1 + R3 178 offline
tests, 473/473 production statements and 186/186 branch destinations; R3 new
executable logic 91/91 lines and 48/48 branch destinations. Pending normal review/merge and
canonical verification. Bench gates and other R slices remain unchanged.

## Proposed next comparison — mesh transit vs digital radio frames

1. Check frame and firmware feasibility: complete proof/grant encoding, target packet cap, bounded MCU buffering and storage budget. Use software and test mint first; hardware remains unrun and separately gated.
2. Compare the existing authenticated FIPS transit pause with FIPS-blind store-and-forward radio admission, testing per-frame proofs and authenticated prepaid tabs against a matched unpaid relay. Keep this distinct from Phase 7's Ethernet MAC gate and from VT bench acceptance.
3. Reconcile delivered bytes, relay attempts/airtime, credit, deferred settlement and recovery after exhaustion or interruption. Report feasibility and overhead even if the full-proof frame gate fails.

**Exit:** recorded [A/B evidence and accounting](EXPERIMENTS.md#candidate-follow-on--mesh-transit-vs-radio-frame-enforcement-not-run), with an explicit decision on which service each gate can sell. Chained tabs and price-aware bonding are follow-ons; neither is needed for this comparison.

## Phase 0 — Seams (1 week)

Confirm F1–F4 from the plan, and run the three experiments that can invalidate
the design.

Status: A and B are done. The nft half of E is done on `veth`; the `ndsctl` half
is blocked on a real AP.

- **A** — do FIPS counters count frame bytes or payload bytes?
- **B** — how fast does a peer ACL change take effect?
- **E** — does `ndsctl` deauthorisation stop EtherType `0x2121` frames?

**Exit:** `docs/0007-current-enforcement.md` states, with raw output, exactly
what a gate can enforce today with zero patches.

## Phase 1 — Sidecar, zero FIPS changes (2–3 weeks)

`tollgate-fips`: a control-socket client that admits (ACL files), meters
(`fipsctl show links` / `show peers`), and evicts (`disconnect`).

Status: the interface (`docs/0008`), the meter/session core, durable eviction,
ACL writes and 32 unit tests are in `sidecar/`. The meter has run read-only
against `host-b` (`results/S-2026-11-03-sidecar-meter.md`). Exp C is done on
a two-node lab (`results/C-2026-11-03-cut-readmit.md`): a bare disconnect is
undone by `auto_connect` in 6.5–6.9 s; deny + wait + disconnect holds, and
re-admission costs 2.7–2.9 s (n=4). Exp H shows ACL-deny re-parents a
three-node triangle in 109 ms, with one link of churn and sticky parent choice
(`results/H-2026-11-03-reparent.md`). The Phase 1 demo now uses real offline
ecash: unpaid traffic rode free for 14,274 B, a durable eviction stopped it,
and a prepaid re-admission cost ≈1.75 s
(`results/DEMO-2026-11-03-buyer-exhausts.md`). The pause itself is still
missing; that is patch (b).

- **C** — cost of cut and re-admit; does the payment lane survive?
- **H** — can ACL-deny force re-parenting, and how much churn?

**Exit:** a demo where a buyer exhausts, is cut, and must re-pay; both sides'
counters reconcile to the byte; the absence of pause semantics is documented
as the reason the demo is crude.

## Phase 2 — Four transports (parallel, ~2 weeks each)

TCP → Ethernet → BLE → Tor, all behind the same gate interface.

Status: the cut/re-admit acceptance test passes over TCP
(`results/01-tcp-2026-11-03.md`). Ethernet is done too: beacon discovery,
metering, runtime admission, and pause on a dual-homed A–B–C chain
(`results/01-ethernet-2026-11-03.md`, `results/PE-2026-11-03-pause-ethernet.md`).
BLE and Tor are not started.

**Exit:** the same state-machine log and counter reconciliation on all four.
The Ethernet demo includes the beacon advertisement path; BLE uses
`mark_verified` as its payer hook.

## Phase 3 — Local mint + receiver spent journal (2–3 weeks)

Self-issued ecash, durable nullifier journal, P2PK to the seller, exposure
caps, batched settlement.

Status: the journal core is implemented (`sidecar/tollgate_fips/journal.py`,
13 tests, `docs/0009`): RESERVED → SETTLED | SPENT, WAL + `synchronous=FULL`,
crash recovery treats old reservations as SPENT, and the keyset admission
predicate uses `final_expiry` as a settlement deadline. Settlement is implemented: a `SettlementWorker` redeems the accepted P2PK token
at the mint, then sets the journal SETTLED and releases the exposure
(`results/SETTLE-2026-11-03-redeem.md`), and four tokens settle in one swap
(1 sat versus ~4; `results/BATCH-2026-11-03.md`). A `SettlementDaemon`
drains the vault on a timer with exponential backoff, bounds retries with a
durable dead letter, and exposes `health()`
(`results/DRAIN-2026-11-03-daemon.md`, `results/DEADLETTER-2026-11-03.md`). The exposure cap is
implemented (`sidecar/tollgate_fips/exposure.py`, 10 tests, `docs/0010`): per
payer/mint/unit, reserved before the journal row so a crash overstates rather
than understates. `PaymentGate` orders verifier → exposure → journal and
returns a receipt (`sidecar/tollgate_fips/payment.py`, 8 tests, `docs/0011`).
A real Nutshell 0.21.0 `FakeWallet` mint runs in `harness/mint/`; a 50 sat
P2PK+DLEQ token verifies offline with the mint stopped
(`results/F-2026-11-03-offline-verify.md`). The verified proofs also run through
`PaymentGate`/journal/exposure; a second process refuses the replay and
settlement clears the exposure. The verifier is still a lab script; FIPS session
continuity remains. Exp G is done: Nutshell still accepts a spend after
`final_expiry`, so the receiver predicate is the only guard
(`results/G-2026-11-03-final-expiry.md`).

- **F** — keep paying with the mint stopped.
- **G** — what happens after keyset `final_expiry`?

**Exit:** a full session with the mint process killed; no double spend
accepted after a receiver restart; exposure never exceeds the cap.

## Phase 4 — FIPS changes (local patches, out-of-band conversation)

- (a) runtime admission mutation over the control socket — **implemented**
- (b) per-peer forwarding role — **the pause enabler**, implemented
- (c) price input into `link_cost`, with hysteresis — **implemented**

Status: (b) is implemented locally and passes an A–B–C chain test
(`0001-per-peer-forwarding.patch` in the private patches repo, result `PB-2026-11-03`): transit from
a blocked peer is dropped while its link, Noise session and local path stay.
A four-node star now shows the block is isolated to one client: A→D fails while
C→D, A→B and the A–B link stay up, and drops are filed under A only, n=3
(`results/MP-2026-11-03-multi-peer-isolation.md`).
(a) is implemented too: runtime admission saves 0.86–1.40 s per re-admission
(`results/A2-2026-11-03-runtime-admission.md`). (c) is implemented as a local
`set_price` multiplier: a 1.0 penalty moved a diamond leaf's parent in
351–513 ms with routing intact, while 0.05 stayed inside hysteresis
(`results/PRICE-2026-11-03-local-cost.md`). The sidecar's
`FipsGate.pause()`/`resume()` use `set_forwarding` via `UnixControl` and were
validated against the patched seller. A seller controller now drives the loop from session state
(`sidecar/tollgate_fips/controller.py`, `results/CTRL-2026-11-03-seller-controller.md`).
The capstone (`results/PD-2026-11-03-pause-payment.md`) runs unpaid → paid →
exhaust → pause → renew on the patched chain with real ecash and no disconnect:
A→C is blocked while A→B and the link survive; the link id is preserved. Six
runs (3 UDP, 3 TCP) all preserve the link and resume on it, and policy-dropped
bytes are attributed per peer and excluded from billing. The patch is unmerged;
no public FIPS interaction.

**Exit:** patches that make `grace` implementable; Exp C and H evidence
attached; a Signal write-up prepared, not sent.

## Phase 5 — Spec PRs (`OpenTollGate/tollgate`)

P1 endpoint advertisement + port removal · P2 scope · P3 wire-byte metering ·
P4 pause and renewal.

Status: all four drafts are written and cite the latest results; P4 now cites
PB/PD and the patched forwarding role. No PR has been opened. See
`spec-drafts/README.md` for branch/title/evidence mapping.

**Exit:** four PRs, each citing experiment IDs and linking its result file.

## Phase 6 — Channels and fungibility

Replace discrete tokens with `cdk-spilman` behind the same interface. Evaluate
Granola-style cross-mint swaps as a **treasury** path, not a gate path.

Decision (`docs/0018-treasury-plane.md`): cross-mint swaps stay out of the gate
path. The gate sees one voucher and one mint; treasury movement is
asynchronous, after settlement, and cannot pause or evict a session.

**Exit:** channel path working; Exp J measured as a buyer-side time-to-pay
number, with no swap in admission.

## Phase 7 — Frame gate

nft `netdev` chain on `ether type 0x2121` with an authorised-MAC set, wired to
the module; 802.1X / OWE / per-client VLAN evaluated as the stronger option.

- **E2** drop cost at 1k/10k/100k pps — done: lossless at ~99k pps,
  CPU inconclusive (`results/E2-2026-11-03-frame-gate-throughput.md`)
- **E3** does 802.11s association alone pass frames?
- **E4** per-MAC token bucket: nft vs tc/BPF — done: per-MAC and identical
  in effect; nft is the smallest
  (`results/E4-2026-11-03-per-mac-token-bucket.md`)
- **FrameGate module** — nft rule/set driven from Python, real-tool demo,
  wired to durable eviction (`docs/0017-frame-gate-module.md`,
  `results/FRAMEGATE-2026-11-03-module.md`)

**Exit:** unauthorised MACs cannot put `0x2121` frames on the link at line
rate, and the doc says plainly that this is rate control, not authorisation.

## VT R2 — bench preparation (2026-12-29)

Local R2 preparation/replay is implemented; human review, merge and canonical
verification are still required. [Runbook](experiments/virtual-transports/bench-runbook.md)
freezes comparison order, workloads, profile/direction cells, evidence names,
faults and stop/cleanup gates without any target execution.
[Evidence](results/VT-r2-2026-12-29.md) records 111 offline tests and 100% new
line/branch coverage (35/35 statements, 6/6 branch destinations), plus the existing
sidecar suite. Hardware/paid VT-01 acceptance remains NOT RUN and separately gated;
no other R slice or production readiness is claimed.
