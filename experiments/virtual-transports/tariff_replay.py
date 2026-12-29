"""Finite synthetic VT-06 replay. No networking, payment or controller adapters."""
import argparse
import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator, ValidationError

MAX_BYTES = 2_000_000
SCHEMA = json.loads(Path(__file__).with_name("tariff-replay-v1.schema.json").read_text())


def headroom(sample):
    """Unknown/stale capacity cannot authorize use, even on an accepted quote."""
    if sample["capacity"] is None or not sample["fresh"]:
        return 0
    return max(0, sample["capacity"] - sample["background"] - sample["reserve"])


def allowance(sample, ceiling):
    """Integer bytes per one-second tick, bounded by reserve and latency."""
    if sample["failed"] or sample["latency_base_ms"] is None:
        return 0
    room = headroom(sample)
    if not room:
        return 0
    latency_room = ((ceiling - sample["latency_base_ms"]) * sample["capacity"]
                    // sample["latency_slope_ms"] - sample["background"])
    return max(0, min(room, latency_room))


def simulate(data, discount):
    quotes, rows = {}, []
    spend = delivered = price_changes = allocation_changes = 0
    previous_prices = previous_allocation = None
    for tick in data["ticks"]:
        samples = tick["samples"]
        limits = {leg: allowance(s, data["max_latency_ms"]) for leg, s in samples.items()}
        shared = tick["shared"]
        shared_limit = headroom(shared) if shared is not None else tick["demand_bytes"]
        quote_id = tick["quote_id"]
        if quote_id not in quotes:
            prices = {}
            for leg, tariff in data["legs"].items():
                price = tariff["price"]
                if discount and tick["demand_bytes"] > 0 and limits[leg] > 0 and shared_limit > 0:
                    price = max(tariff["floor"], (price * (10000 - tariff["discount_bps"]) + 9999) // 10000)
                prices[leg] = price
            quotes[quote_id] = prices
        prices = quotes[quote_id]
        remaining = min(tick["demand_bytes"], shared_limit)
        allocation = dict.fromkeys(samples, 0)
        for leg in sorted(samples, key=lambda leg: (prices[leg], leg)):
            price = prices[leg]
            affordable = (data["budget_msat"] - spend) // price if price else remaining
            count = min(remaining, limits[leg], affordable)
            allocation[leg] = count
            spend += count * price
            remaining -= count
        count = sum(allocation.values())
        delivered += count
        legs = {}
        latencies = []
        for leg, s in samples.items():
            known = s["capacity"] is not None and s["fresh"]
            carried = s["background"] + allocation[leg]
            latency = None
            if allocation[leg]:
                latency = s["latency_base_ms"] + s["latency_slope_ms"] * carried / s["capacity"]
                latencies.append(latency)
            legs[leg] = {
                "delivered_bytes": allocation[leg], "loaded_latency_ms": latency,
                "reserve_remaining_bytes": s["capacity"] - carried if known else None,
                "utilization": carried / s["capacity"] if known else None,
            }
        if previous_prices is not None:
            price_changes += prices != previous_prices
            allocation_changes += allocation != previous_allocation
        previous_prices, previous_allocation = prices, allocation
        rows.append({"quote_id": quote_id, "prices": prices, "legs": legs,
                     "demand_bytes": tick["demand_bytes"], "delivered_bytes": count,
                     "loaded_latency_ms": max(latencies) if latencies else None,
                     "cumulative_spend_msat": spend,
                     "shared_reserve_remaining_bytes": (
                         shared["capacity"] - shared["background"] - count
                         if shared is not None and shared["capacity"] is not None and shared["fresh"] else None)})
    return {"rows": rows, "spend_msat": spend, "delivered_bytes": delivered,
            "mean_delivered_bytes_per_second": delivered / len(rows),
            "unmet_ticks": sum(r["delivered_bytes"] < r["demand_bytes"] for r in rows),
            "zero_delivery_ticks": sum(r["delivered_bytes"] == 0 for r in rows),
            "price_changes": price_changes, "allocation_changes": allocation_changes}


def compare(data):
    """Validate a strict synthetic contract and replay identical demand twice."""
    Draft202012Validator(SCHEMA).validate(data)
    for tariff in data["legs"].values():
        if tariff["floor"] > tariff["price"]:
            raise ValueError("floor exceeds fixed tariff")
    for tick in data["ticks"]:
        if tick["samples"].keys() != data["legs"].keys():
            raise ValueError("sample legs must equal tariff legs")
    return {"schema_version": "vt-tariff-result-v1", "synthetic": True,
            "tick_seconds": 1, "fixed": simulate(data, False),
            "discount": simulate(data, True)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    args = parser.parse_args(argv)
    try:
        with open(args.manifest, "rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("input exceeds byte limit")
        result = compare(json.loads(raw))
    except (OSError, ValueError, ValidationError) as error:
        print(f"invalid replay: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
