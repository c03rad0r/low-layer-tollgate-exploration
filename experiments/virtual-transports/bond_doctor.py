"""Read-only, platform-independent evidence analysis. No collectors or actuators."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import statistics

from jsonschema import Draft202012Validator, FormatChecker, ValidationError

SCHEMA = Path(__file__).with_name('evidence-v1.schema.json')
MODES = ('direct', 'relay-a', 'relay-b', 'bond')


def validate(data):
    Draft202012Validator(json.loads(SCHEMA.read_text()), format_checker=FormatChecker()).validate(data)


def reading(sample):
    return sample['value'] if sample['status'] == 'ok' else None


def percentile(values, fraction):
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    low, high = math.floor(position), math.ceil(position)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def diagnose(run):
    socket = run['socket']
    flows = socket['subflows']
    facts = [f"mode={run['mode']}", f"socket_status={socket['status']}"]
    if socket['status'] != 'ok' or any(f['status'] != 'ok' or f['reset'] or f['end_bytes'] < f['start_bytes'] for f in flows):
        classification = 'insufficient-evidence'
    elif socket['expected_route'] != socket['observed_route'] or any(
            f['expected_device'] != f['observed_device'] or
            f['expected_address_class'] != f['observed_address_class'] or f['role'] == 'unexpected' for f in flows):
        classification = 'wrong-egress'
    elif not socket['negotiated'] or socket['fallback'] or len({f['leg'] for f in flows}) < 2:
        classification = 'no-provable-bond'
    elif any(f['role'] == 'backup' or f['end_bytes'] == f['start_bytes'] for f in flows):
        classification = 'present-but-idle-or-backup'
    else:
        classification = 'bond-observed'
    facts += [f"leg={f['leg']} role={f['role']} delta_bytes={f['end_bytes'] - f['start_bytes']} reset={f['reset']}" for f in flows]
    capacity, carried = reading(run['capacity']), reading(run['carried'])
    headroom = None
    utilization = None
    if capacity is not None and capacity > 0 and carried is not None:
        headroom = capacity - carried
        utilization = carried / capacity
    delivered = run['delivered_bytes']
    paid = run['quote']['buyer_msat'] - run['quote']['refund_msat']
    return dict(classification=classification, observations=facts,
                hypotheses=run['hints'],
                advice=['Verify actual benchmark socket, both directions, independent routes and raw counters; no automatic remediation.',
                        'Capacity is an aged estimate, not inferred from idle traffic; shared paths need joint calibration.'],
                headroom_mbps=headroom, utilization=utilization,
                payload_efficiency=delivered / run['wire_bytes'] if run['wire_bytes'] else None,
                msat_per_delivered_GB=paid * 1e9 / delivered if delivered else None,
                msat_per_delivered_GiB=paid * 2**30 / delivered if delivered else None)


def speed(runs, gates):
    blocks = defaultdict(list)
    for r in runs:
        blocks[(r['session'], r['block'])].append(r)
    pairs, rtts, direct_deltas = [], [], []
    for block in blocks.values():
        modes = {r['mode']: r for r in block}
        if len(block) != 4 or set(modes) != set(MODES):
            return {'status': 'INSUFFICIENT', 'reason': 'missing or duplicate matched mode'}
        if len({(r['target'], r['endpoint'], r['tunnel'], r['workload'], r['duration_s']) for r in block}) != 1:
            return {'status': 'INSUFFICIENT', 'reason': 'unmatched target/endpoint/tunnel/workload/duration'}
        if diagnose(modes['bond'])['classification'] != 'bond-observed':
            return {'status': 'INSUFFICIENT', 'reason': 'bond not proven'}
        rates = {m: reading(r['goodput']) for m, r in modes.items()}
        latency = {m: reading(r['loaded_rtt']) for m, r in modes.items()}
        if None in rates.values() or None in latency.values():
            return {'status': 'INSUFFICIENT', 'reason': 'missing/stale/unsupported measurement'}
        best = max(rates['relay-a'], rates['relay-b'])
        best_rtt = latency[max(('relay-a', 'relay-b'), key=lambda m: rates[m])]
        if best == 0 or best_rtt == 0:
            return {'status': 'INSUFFICIENT', 'reason': 'zero reference denominator'}
        pairs.append(rates['bond'] / best - 1)
        rtts.append(latency['bond'] / best_rtt)
        direct_deltas.append(rates['relay-a'] - rates['direct'])
    if len(pairs) < gates['min_blocks'] or len({r['session'] for r in runs}) < gates['min_sessions']:
        return {'status': 'INSUFFICIENT', 'reason': 'too few paired blocks or sessions'}
    # Distribution-free conservative interval for the population median: order-statistic
    # tails each <= .025 under Binomial(n,.5). No normality or bootstrap RNG.
    n = len(pairs)
    k = max(i for i in range(n // 2 + 1) if sum(math.comb(n, j) for j in range(i)) / 2**n <= .025)
    ordered = sorted(pairs)
    interval = [ordered[k - 1], ordered[n - k]]
    median = statistics.median(pairs)
    latency_ratio = statistics.median(rtts)
    passed = median >= gates['uplift'] and interval[0] > 0 and latency_ratio <= gates['rtt_ratio']
    return dict(status='PASS' if passed else 'FAIL', paired_blocks=n,
                median_paired_uplift=median, median_uplift_ci95=interval,
                median_loaded_rtt_ratio=latency_ratio, spread_uplift=[min(pairs), max(pairs)],
                relay_only_regression=statistics.median(direct_deltas) < 0,
                bonded_regression=median < 0)


def resilience(runs, gates):
    events = [e for r in runs if r['mode'] == 'bond' for e in r['failures']]
    primary = [e for e in events if e['kind'] == 'primary' and e['status'] == 'ok']
    common = sum(e['kind'] == 'correlated' for e in events)
    if len(primary) < gates['min_primary_events'] or any(e['status'] != 'ok' for e in events) or common:
        return dict(status='INSUFFICIENT', correlated_events=common,
                    reason='independent primary trials required; unknown/common failures disclosed')
    gaps = [e['interruption_s'] for e in primary]
    p95 = percentile(gaps, .95)
    survived = all(e['survived'] for e in primary)
    recovery = min(e['recovered_mbps'] for e in primary)
    return dict(status='PASS' if p95 <= gates['max_interruption_s'] and survived and recovery >= gates['min_recovery_mbps'] else 'FAIL',
                primary_events=len(primary), p50_interruption_s=percentile(gaps, .5),
                p95_interruption_s=p95, session_survival=survived, minimum_recovered_mbps=recovery,
                correlated_events=common)


def economics(runs):
    quotes = [r['quote'] for r in runs]
    if any(q['status'] != 'ok' for q in quotes):
        return dict(status='INSUFFICIENT', reason='missing/stale/unsupported ledger')
    violations = []
    for r in runs:
        q = r['quote']
        expected = max(0, q['meter_bytes'] - q['control_allowance_bytes']) / q['bytes_per_msat']
        net = q['buyer_msat'] - q['refund_msat']
        if (abs(net - expected) > q['rounding_msat'] or
                abs(q['seller_msat'] - net) > q['rounding_msat'] or
                q['meter_bytes'] != q['independent_bytes'] or
                q['buyer_msat'] > q['budget_msat'] or not q['authorized'] or
                q['direction'] != r['direction']):
            violations.append(r['run_id'])
    return dict(status='FAIL' if violations else 'PASS', violating_runs=violations,
                zero_delivery_runs=sum(r['delivered_bytes'] == 0 for r in runs))


def analyze(data):
    validate(data)
    groups = defaultdict(list)
    for r in data['runs']:
        groups[(r['profile'], r['direction'], r['workload'])].append(r)
    reports = []
    for (profile, direction, workload), runs in groups.items():
        s, r, e = speed(runs, data['gates']), resilience(runs, data['gates']), economics(runs)
        reports.append(dict(profile=profile, direction=direction, workload=workload,
                            speed=s, resilience=r, economics=e,
                            combined_claim=all(x['status'] == 'PASS' for x in (s, r, e))))
    return dict(version=1, evidence_kind=data['fixture'], groups=reports,
                runs=[dict(run_id=r['run_id'], **diagnose(r)) for r in data['runs']],
                limitation='Fixture replay only. No physical acceptance, SLA, live pricing or routing authority.')


def metrics(data):
    validate(data)
    # Latest manifest sample per bounded label tuple, not a series per run.
    latest = {(r['direction'], r['mode']): r for r in data['runs']}
    lines = []
    for (direction, mode), r in sorted(latest.items()):
        labels = f'fixture="{data["fixture"]}",direction="{direction}",mode="{mode}",leg="aggregate"'
        value = reading(r['goodput'])
        lines.append(f'bond_sample_available{{{labels}}} {int(value is not None)}')
        values = {'goodput_mbps': value, 'loaded_rtt_ms': reading(r['loaded_rtt']),
                  'headroom_mbps': diagnose(r)['headroom_mbps'],
                  'spend_msat': r['quote']['buyer_msat'] if r['quote']['status'] == 'ok' else None,
                  'primary_failure_count': sum(e['kind'] == 'primary' for e in r['failures'])}
        for name, value in values.items():
            if value is not None:
                lines.append(f'bond_{name}{{{labels}}} {value}')
        for flow in r['socket']['subflows']:
            flabels = labels.replace('leg="aggregate"', f'leg="{flow["leg"]}"')
            available = flow['status'] == 'ok' and not flow['reset'] and flow['end_bytes'] >= flow['start_bytes']
            lines.append(f'bond_subflow_sample_available{{{flabels}}} {int(available)}')
            if available:
                lines.append(f'bond_subflow_progress_bytes{{{flabels}}} {flow["end_bytes"] - flow["start_bytes"]}')
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path)
    parser.add_argument('--metrics', action='store_true')
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.evidence.read_text())
        output = metrics(data) if args.metrics else json.dumps(analyze(data), indent=2)
    except (OSError, ValueError, ValidationError) as error:
        print(json.dumps({'error': str(error)}))
        return 2
    print(output)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
