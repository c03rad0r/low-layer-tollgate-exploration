# RF0 — bounded offline feasibility, not a radio implementation

Operator authorization on 2026-12-30 extends the planning-only baseline to local
files/synthetic credit/mocked settlement. Physical RF/VT **NOT RUN**. No protocol,
cryptography, radio driver, live mint, wallet, FIPS or deployment is implemented.

## Sources and boundary

* Existing lab: Nutshell **0.21.0**, `harness/mint/verify_token.py`, legacy
  secp256k1 Cashu, NUT-11 one-of-one P2PK and NUT-12 DLEQ. Not BLS.
* Encoding reference: cashubtc/nuts commit
  `fcf80f940ae3669f641bdbc6b0ab28646a66a497`,
  [legacy/00.md](https://github.com/cashubtc/nuts/blob/fcf80f940ae3669f641bdbc6b0ab28646a66a497/legacy/00.md),
  [legacy/11.md](https://github.com/cashubtc/nuts/blob/fcf80f940ae3669f641bdbc6b0ab28646a66a497/legacy/11.md),
  [12.md](https://github.com/cashubtc/nuts/blob/fcf80f940ae3669f641bdbc6b0ab28646a66a497/12.md).
  Current NUT-00 has changed to BLS; it must NOT silently replace the existing
  lab profile. No issuer/wallet/locked-proof/redemption interoperability vectors
  have been supplied for that profile: BLS comparison **INSUFFICIENT**.
* Serialization: `cbor2==5.6.5` (RFC 8949 CBOR); Python stdlib JSON/base64.
  `serialize_sizes.py` has zero points/scalars/signatures, `mint.invalid`, amount
  1, all-zero 8-byte keyset ID. These are **invalid nonspendable shape fixtures**,
  not verification vectors. No signature creation or crypto measurements.
* Radio input: 255 bytes from ADR 0026 / RF0, **unverified proposed LR2021 FLRC
  cap**. Firmware revision, PHY settings and whether this includes CRC/address/
  length bytes are unknown. No device/datasheet claim is made. Preamble, sync,
  coding, ramp, turnaround and ACK airtime are unknown, not zero.

A reference stack is application -> FMP -> authenticated FIPS carrier -> PHY.
Its wire format/counters are version-dependent; this work neither reconstructs
nor substitutes for that stack. B is opaque payload -> existing authenticated
outer-frame implementation (not selected) -> PHY. B is not an FIPS peer or an
IP MTU, cannot identify encrypted inner control, and promises only local TX.
There is no established B outer-frame encoding in this repository. Therefore
actual B0/B1/B2 complete radio rows cannot be FIT.

## Complete-field ledger and classification

| Profile/message | Known serialized material | Missing fields/costs | Verdict at proposed 255 cap |
|---|---|---|---|
| B0 unpaid data | Workload bytes only | Version/type/length, link identity, sequence/replay, authentication, fragment ID/index/count/expiry, PHY boundary | INSUFFICIENT |
| B1 one locked proof each data frame | Legacy token CBOR 516 B, binary `crawB` 521 B, text `cashuB` 694 B; includes mint URL, unit, keyset ID, amount, 161 B P2PK secret (nonce + compressed seller key), 33 B C, 3 x 32 B DLEQ values, 147 B witness and all container/key/length bytes | Outer fields above, payload and fragment/auth overhead; mint/keyset trust, grant scope and expiry outside token | NO FIT for a single frame, even before outer bytes |
| B2 purchase / renewal | Same 521 B binary shape (or 694 B text); distinct payment IDs must be replay-journaled | Authenticated presenter, accepted terms, quote revision, fixed increment, grant ID/status/ACK, lengths, replay and fragment metadata | NO FIT as one-frame purchase; multi-frame INSUFFICIENT |
| B2 data | Token need not repeat; cached accepted credit | Complete authenticated header/grant/replay/fragment encoding unknown | INSUFFICIENT |
| BLS any locked proof | No complete compatible vector/library/issuer/wallet/redemption profile supplied | All interoperability, witness/conditions, provisioning and measurement | INSUFFICIENT; no 48+33/81/113-byte claims |
| A FIPS reference | Historical TCP/Ethernet evidence, not this RF fixture | Pinned current FMP/carrier serialization, radio overhead/distribution and matched measurements | INSUFFICIENT RF evidence; separate reference only |

Token witness is included conservatively in the serialized shape; a particular
wallet may attach it at spending time instead, but omitting it does not establish
safe radio authorization. DLEQ establishes neither unspentness nor delivery.
Cached denomination keys require trusted provisioning, rotation/refresh traffic,
RAM and flash; no claim that they are free or all sent per frame.

## Explicit synthetic arithmetic control

`feasibility.py` accepts exactly the fields below (integers 0..10^9 or null),
requires positive messages, and returns FIT_SYNTHETIC, NO_FIT or INSUFFICIENT.
FIT_SYNTHETIC is **arithmetic only**, never a supported encoding. Airtime stays
null unless a full per-frame duration is supplied; it excludes purchase/renewal
unless separately budgeted. Do not interpret it as measured total RF airtime.

Freeze an **illustrative** 40 B outer overhead + 8 B fragment metadata, cap 255,
queue 1024 B, journal 4096 B, startup 600 B, renewal 100 B. These are explicit
assumptions, NOT protocol fields. Actual software/device inputs remain unknown.
At residual 207 B: 32 B workload -> 1 fragment, 80 B data;
400 B -> 2, 496 B; 1280 B -> 7, 1616 B. These are chosen workload sizes, not an
observed FIPS distribution. Queueing cannot rescue oversize unfragmented frames.
For 400 B workload a short tab of 1 message costs 1196 B total; 10 costs 5660 B
(566/message); 1000 costs 496700 B (496.7/message), one startup and one renewal.
Actual 521 B purchase needs at least 3 such illustrative fragments (665 B);
renewal likewise, so a real purchase is not modeled by the illustrative 600 B.
No free or unpaid fragments may enter forwarding: collect a bounded purchase
separately, authenticate/validate/reserve it before any billable TX.

## Resource and stop budget for future fixture

These are ceilings for the offline mock, not observed MCU capacity:

| Resource | Frozen ceiling / rule | Actual RF status |
|---|---|---|
| Hardware RX FIFO | Must confirm whole-frame 255 B boundary or stage safely | unknown |
| MCU whole-frame staging | 2 x 255 B, partial purchase max 1024 B, expire 1000 ms | allocation/timing unknown |
| Verification workspace / flash | Measure library, stack high-water and binary on selected MCU | unknown; no zero placeholder |
| Software data TX queue | 4 frames / 1020 B, dwell 1000 ms, drop-new with counter | synthetic ceiling only |
| Top-up control | Separate 1 x 1024 B assembly, 1 request/tick; available at zero credit | no outer implementation |
| Replay/grant journal | 16 grants, 32 usage records, 4096 B target; refuse before full, no eviction/replay reuse | record encoding/durability/wear unknown |
| Credit/exposure | Fixed increments, max 1000 units outstanding; one authenticated key/tab | synthetic only |

Future measured workload gates: minimum useful payload 32 B, delivered goodput
32 B/s, loaded response <=1000 ms, total airtime overhead <=4x unpaid matched
control, <=4096 B journal and measured device RAM/flash ceiling, max 3 outgoing
attempts per logical frame, explicit spend cap, recovery <=1000 ms. Limits are
proposals frozen for a future fixture; unknown airtime/resources prevent passing.
Sender splitting, bounded reassembly with expiry, authenticated fragment IDs and
logical-vs-fragment billing need an established profile before device work.
No new protocol is specified here. RF1 may exercise abstract accounting only;
actual B1/B2 radio eligibility and performance comparisons remain blocked.
