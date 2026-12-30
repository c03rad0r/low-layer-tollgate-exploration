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
frame. Logical tariff is 2 units/frame, charged at first simulated outgoing TX
from a reserved authorization; seller absorbs retries and refunds missed service
on completion/expiry. Attempt tariff reserves 2 units x authorized attempts;
airtime tariff reserves 10 units x attempts, **each attempt assumed 10 arbitrary
airtime units**, not measured microseconds. Only one tariff per model. Maximum
3 attempts, four queued complete frames (<=1020 B), dwell <=1000 ticks/ms input,
32 permanent usage IDs, 16 permanent purchase IDs. Refuse on journal exhaustion;
no unsafe replay eviction. Credit and unsettled exposure independently <=1000.
Purchase is a separate control operation, not blocked by data queue/exhaustion;
fixture driver bounds all operations. No actual rate limiter/outer lane exists.

The identical fixed path/loss schedule for logical and attempt tests is receive
complete -> validate fixture terms -> reserve -> enqueue -> 2 TX attempts -> no
receiver receipt -> finish. Unpaid B0/control would enqueue/TX the same bytes
with no grants, reserves or settlement. The paid abstract model refuses unpaid
billable frames but `local()` remains unbilled as A's **policy intention**, not
an FIPS implementation. No causal speed/overhead comparison with A is claimed.
Unit tests keep TX count and independently injected reception distinct: two TX
attempts can yield zero received bytes. Fixed synthetic schedules isolate cost:
logical retry then missed deadline refunds 2; attempts charge 4; airtime two
attempts would charge 20. No measured stage time, RTT, RAM, CPU or goodput exists.

## Reconciliation and restart

`purchased = credit + reserved + charged`; refunds reduce net charged and remain
separately counted. `purchased = settled + outstanding` independently. Receipt
controls delivered bytes, not settlement. Mock settlement false = ambiguous/
pending, true = confirmed. Only confirmation clears outstanding exposure;
settlement never recredits data. Identical payment/frame retries return duplicate;
conflicting ownership/terms are rejected. No duplicate grant/debit. Same key
label can recover a checkpoint; unrelated key cannot consume its balance.
Every transition is checked across trusted restart snapshots in tests. Partial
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

Input: JSON `{ "tariff": "logical", "events": [...] }`. Events are positional
arrays `purchase(id,key,amount)`, `admit(id,key,size,max_attempts,at)`, `tx(id,at)`,
`finish(id,received_bool)`, `settle(payment_id,confirmed_bool)`; report is numeric
reconciliation only. Invalid traces exit 2. These are local test instructions,
not protocol messages, trusted checkpoint parsing or public API support.
