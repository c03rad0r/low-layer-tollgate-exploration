"""Tests written before the R4 implementation; no live services required."""
import copy
import json
from pathlib import Path
import runpy
import sys

import pytest
from jsonschema import ValidationError

import tariff_replay as tr

ROOT = Path(__file__).resolve().parents[1]


def sample(**updates):
    value = dict(capacity=100, fresh=True, background=10, reserve=20,
                 failed=False, latency_base_ms=10, latency_slope_ms=100)
    return value | updates


def fixture():
    return dict(schema_version="vt-tariff-v1", synthetic=True, budget_msat=1000,
                max_latency_ms=60, legs={"a": dict(price=10, floor=6, discount_bps=5000),
                                        "b": dict(price=20, floor=10, discount_bps=2500)},
                ticks=[dict(quote_id="q1", demand_bytes=80,
                            samples={"a": sample(), "b": sample()}, shared=None)])


def replay(value=None):
    return tr.compare(fixture() if value is None else value)


def test_exact_comparison_and_immutable_quotes():
    data = fixture()
    data["ticks"] += [copy.deepcopy(data["ticks"][0])]
    data["ticks"][1]["samples"]["a"]["background"] = 95
    result = replay(data)
    fixed, discount = result["fixed"], result["discount"]
    assert fixed["rows"][0]["prices"] == {"a": 10, "b": 20}
    assert discount["rows"][0]["prices"] == {"a": 6, "b": 15}
    assert discount["rows"][1]["prices"] == discount["rows"][0]["prices"]
    assert fixed["delivered_bytes"] == 70
    assert fixed["spend_msat"] == 1000
    assert discount["delivered_bytes"] == 90
    assert discount["spend_msat"] == 990
    assert discount["rows"][0]["loaded_latency_ms"] == 60
    assert discount["rows"][0]["legs"]["a"]["reserve_remaining_bytes"] == 50
    assert discount["rows"][0]["legs"]["a"]["utilization"] == 0.5
    assert discount["price_changes"] == 0
    assert discount["allocation_changes"] == 1
    assert discount["unmet_ticks"] == 1
    assert data["ticks"][0] == fixture()["ticks"][0]  # input not mutated


@pytest.mark.parametrize("updates", [dict(fresh=False), dict(capacity=None),
    dict(failed=True), dict(background=100), dict(reserve=100),
    dict(latency_base_ms=None), dict(latency_base_ms=80)])
def test_ineligible_never_discount_or_deliver(updates):
    data = fixture()
    data["legs"] = {"a": data["legs"]["a"]}
    data["ticks"][0]["samples"] = {"a": sample(**updates)}
    out = replay(data)["discount"]
    assert out["delivered_bytes"] == 0
    assert out["rows"][0]["prices"] == {"a": 10}
    assert out["rows"][0]["loaded_latency_ms"] is None
    assert out["zero_delivery_ticks"] == 1


def test_no_demand_not_automatic_discount_and_new_quotes_only():
    data = fixture()
    idle = copy.deepcopy(data["ticks"][0])
    idle["demand_bytes"] = 0
    active = copy.deepcopy(data["ticks"][0])
    new = copy.deepcopy(active)
    new["quote_id"] = "q2"
    data["ticks"] = [idle, active, new]
    data["budget_msat"] = 10000
    out = replay(data)["discount"]
    assert out["rows"][0]["prices"]["a"] == 10
    assert out["rows"][1]["prices"]["a"] == 10
    assert out["rows"][2]["prices"]["a"] == 6
    assert out["price_changes"] == 1
    assert out["zero_delivery_ticks"] == 1
    assert out["rows"][0]["legs"]["a"]["loaded_latency_ms"] is None


@pytest.mark.parametrize("shared,expected", [
    (dict(capacity=50, fresh=True, background=10, reserve=20), 20),
    (dict(capacity=None, fresh=True, background=0, reserve=0), 0),
    (dict(capacity=50, fresh=False, background=0, reserve=0), 0),
    (dict(capacity=10, fresh=True, background=20, reserve=0), 0)])
def test_shared_bottleneck(shared, expected):
    data = fixture()
    data["ticks"][0]["shared"] = shared
    out = replay(data)["discount"]["rows"][0]
    assert out["delivered_bytes"] == expected
    if expected:
        assert out["shared_reserve_remaining_bytes"] == 20
    else:
        assert out["prices"] == {"a": 10, "b": 20}


def test_failure_restoration_reserve_budget_floor_and_stability():
    data = fixture()
    data["budget_msat"] = 10000
    original = data["ticks"][0]
    failure = copy.deepcopy(original)
    failure["quote_id"] = "failure"
    failure["samples"]["a"]["failed"] = True
    restore = copy.deepcopy(original)
    restore["quote_id"] = "restore"
    data["ticks"] = [original, failure, restore, copy.deepcopy(restore)]
    out = replay(data)["discount"]
    assert [r["delivered_bytes"] for r in out["rows"]] == [80, 40, 80, 80]
    assert out["allocation_changes"] == 2
    assert out["price_changes"] == 2
    assert out["mean_delivered_bytes_per_second"] == 70
    for row in out["rows"]:
        assert row["loaded_latency_ms"] <= 60
        assert row["prices"]["a"] >= 6
        for leg in row["legs"].values():
            assert leg["reserve_remaining_bytes"] >= 20
    data["budget_msat"] = 0
    assert replay(data)["discount"]["spend_msat"] == 0


def test_reserve_is_binding_and_cheap_leg_overload_uses_only_eligible_backup():
    data = fixture()
    data["budget_msat"] = 10000
    data["max_latency_ms"] = 1000
    data["ticks"][0]["demand_bytes"] = 200
    out = replay(data)["discount"]["rows"][0]
    assert out["delivered_bytes"] == 140
    assert [s["reserve_remaining_bytes"] for s in out["legs"].values()] == [20, 20]
    data["ticks"][0]["samples"]["a"]["background"] = 95
    out = replay(data)["discount"]["rows"][0]
    assert out["prices"] == {"a": 10, "b": 15}
    assert out["legs"]["a"]["delivered_bytes"] == 0
    assert out["delivered_bytes"] == 70
    assert out["legs"]["a"]["reserve_remaining_bytes"] == 5  # existing overload disclosed


def test_unknown_denominators_and_zero_price_discount():
    data = fixture()
    data["legs"]["a"].update(price=0, floor=0, discount_bps=0)
    data["ticks"][0]["samples"]["b"]["capacity"] = None
    out = replay(data)["discount"]
    assert out["spend_msat"] == 0
    assert out["rows"][0]["legs"]["b"]["utilization"] is None
    assert out["rows"][0]["legs"]["b"]["reserve_remaining_bytes"] is None


@pytest.mark.parametrize("change", [
    lambda d: d.update(synthetic=False), lambda d: d.update(extra=1),
    lambda d: d.update(ticks=[]), lambda d: d.update(budget_msat=-1),
    lambda d: d["legs"]["a"].update(discount_bps=5001),
    lambda d: d["legs"]["a"].update(floor=11),
    lambda d: d["ticks"][0]["samples"].pop("a"),
    lambda d: d["ticks"][0].update(demand_bytes=True),
    lambda d: d["ticks"][0]["samples"]["a"].update(capacity=0)])
def test_contract_rejection(change):
    data = fixture()
    change(data)
    with pytest.raises((ValidationError, ValueError)):
        replay(data)


def test_cli_exact_output_and_errors(tmp_path, capsys):
    path = tmp_path / "input.json"
    path.write_text(json.dumps(fixture()))
    assert tr.main([str(path)]) == 0
    assert capsys.readouterr().out == json.dumps(replay(), sort_keys=True, indent=2) + "\n"
    for content in ["{", "{}", " " * (tr.MAX_BYTES + 1)]:
        path.write_text(content)
        assert tr.main([str(path)]) == 2
        assert capsys.readouterr().err.startswith("invalid replay: ")
    assert tr.main([str(tmp_path / "missing")]) == 2
    assert capsys.readouterr().err.startswith("invalid replay: ")
    with pytest.raises(SystemExit) as exc:
        tr.main([])
    assert exc.value.code == 2


def test_script_entrypoint_and_committed_fixture(monkeypatch, capsys):
    path = ROOT / "fixtures" / "tariff-replay" / "tariff-replay.json"
    expected = json.loads((ROOT / "fixtures" / "tariff-replay" / "tariff-replay.expected.json").read_text())
    assert tr.compare(json.loads(path.read_text())) == expected
    monkeypatch.setattr(sys, "argv", ["tariff_replay.py", str(path)])
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(str(ROOT / "tariff_replay.py"), run_name="__main__")
    assert exc.value.code == 0
    assert capsys.readouterr().out == json.dumps(expected, sort_keys=True, indent=2) + "\n"
