# RF1 finite abstract accounting contract

`credit.py` is an **offline synthetic oracle**, not service/gate/authentication,
crypto, wire schema, durable journal, or hardware simulation. CLI reads at most
65536 bytes / 256 events and never opens a socket. Keys are trusted fixture
labels, never authenticated identities. Checkpoints are trusted deep copies of
whole committed transitions, **not disk durability or process/power-cut proof**.
No model event implies real RF0 eligibility. Real B0/B1/B2 encodings remain
blocked. This justified portion can find accounting mistakes without pretending
to measure a feasible radio or implementing a new protocol.

## Fixed model

One unit of service is a synthetic complete frame 1..255 B, not an actual wire
frame. Logical tariff is 2 units/frame, charged once on validated synthetic acceptance
before enqueue; seller absorbs retries and refunds missed service
on completion/expiry. Attempt tariff reserves 2 units x authorized attempts;
airtime tariff reserves 10 units x attempts, **each attempt assumed 10 arbitrary
airtime units**, not measured microseconds. Only one tariff per model. Maximum
3 attempts, four queued complete frames (<=1020 B), dwell <=1000 ticks/ms input,
32 permanent usage IDs, 16 permanent purchase IDs. Refuse on journal exhaustion;
no unsafe replay eviction. Credit and unsettled exposure independently <=1000.
Purchase is a separate control operation, not blocked by data queue/exhaustion;
fixture driver bounds all operations. No actual rate limiter/outer lane exists.

The corrective `matched.py` replay executes an independent unpaid queue control
and logical/attempt/airtime models on the **same 24-event authored schedule**.
The control enqueues/TXs without any grants, reserves or settlement; its finance
slots are inert. Paid arms are funded identically to avoid admission changing
the traffic. Five frames cover successful retry, partial ceiling, lost service,
expiry and retry cap. Each arm records 6 TX, 96 received bytes and 3 drops.
Net charges are 0/4/12/60 for unpaid/logical/attempt/airtime; logical refunds 6,
attempt releases 12 and airtime releases 60 unused units. Full reports/outcomes
are emitted per slot, not just totals. [Corrective raw evidence](../../results/RF1-matched-correction-2026-12-30.md)
retains the original evidence and explains the prior prose-only control gap.

The paid abstract model refuses unpaid billable frames but `local()` remains
unbilled as A's **policy intention**, not an FIPS implementation. No causal
speed/overhead comparison with A is claimed. Receipt is injected separately
from TX. No measured stage time, airtime, RTT, RAM, CPU or goodput exists.

## Reconciliation and restart

`purchased = credit + reserved + charged`; refunds reduce net charged and remain
separately counted. `purchased = settled + outstanding` independently. Receipt
controls delivered bytes, not settlement. Mock settlement false = ambiguous/
pending, true = confirmed. Only confirmation clears outstanding exposure;
settlement never recredits data. Identical payment/frame retries return duplicate;
conflicting ownership/terms are rejected. No duplicate grant/debit. Same key
label can recover a checkpoint; unrelated key cannot consume its balance.
The matched replay checks 24 committed event boundaries per paid tariff using
`Model.snapshot/restore`: immediate report and every remaining outcome/report/
full state match uninterrupted execution (276 suffix comparisons per tariff).
This covers this schedule only, not every possible transition or crash. Partial
attempt ceiling releases unused funds; failed logical service refunds; attempt/
airtime service does not promise reception. These tariffs are never combined.

Purchase replay/closure IDs are retained to bound replay risk. Actual closure,
key rotation, authenticated reconnect/linkability, fragment reassembly, lost
radio ACKs and durable interruption *inside* transitions need the selected
established profile and device/journal implementation; not supplied here. No
clock/key lifecycle or settlement batch/HTTPS cost is inferred from this mock.
Online-confirm-first versus deferred accepting risk, real mint batch sizes
1/4/16, cold/reused HTTPS and intermittent links remain **NOT RUN**. This oracle
only supports RF2/RF3 arithmetic prerequisites, not production purchasing.

## CLI

`python experiments/radio/matched.py` emits the fixed matched schedule, all four
traces, final reconciliation and checkpoint counts as JSON. It takes no input
and opens no sockets. Run without Python optimization so invariant assertions
remain enabled. This is a fixed fixture runner, not a radio or trace-file API.

For the separate general accounting oracle `credit.py`, input: JSON `{ "tariff": "logical", "events": [...] }`. Events are positional
arrays `purchase(id,key,amount)`, `admit(id,key,size,max_attempts,at)`, `tx(id,at)`,
`finish(id,received_bool)`, `settle(payment_id,confirmed_bool)`; report is numeric
reconciliation only. Invalid traces exit 2. These are local test instructions,
not protocol messages, trusted checkpoint parsing or public API support.
