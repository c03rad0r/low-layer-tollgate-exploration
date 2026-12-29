"""Read-only synthetic time-window replay; independent of evidence-v1 gates."""
import argparse
import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator, ValidationError
from bond_doctor import percentile

SCHEMA = Path(__file__).with_name('availability-v1.schema.json')


def validate(data):
    # Reject non-JSON NaN/Infinity even when called directly, before comparisons.
    try:
        json.dumps(data, allow_nan=False)
    except ValueError as exc:
        raise ValidationError('non-finite number') from exc
    Draft202012Validator(json.loads(SCHEMA.read_text())).validate(data)
    start, end = data['window_s']
    if end <= start:
        raise ValidationError('service window must be positive')
    ids = [s['id'] for s in data['scenarios']]
    if len(set(ids)) != len(ids):
        raise ValidationError('duplicate scenario')
    for scenario in data['scenarios']:
        modes = [r['mode'] for r in scenario['runs']]
        if len(set(modes)) != len(modes):
            raise ValidationError('duplicate mode')
        for fault in scenario['faults']:
            if not start <= fault['at_s'] <= end:
                raise ValidationError('fault outside service window')
        for run in scenario['runs']:
            cursor = start
            for sample in run['samples']:
                if sample['start_s'] != cursor or sample['end_s'] <= cursor:
                    raise ValidationError('samples must tile window in order; encode gaps as null')
                cursor = sample['end_s']
            if cursor != end:
                raise ValidationError('samples must end at service window end')


def summarize(run, window, thresholds):
    totals = dict(available=0, unavailable=0, unknown=0)
    outages = []
    active = None
    recovery_start = None
    for sample in run['samples']:
        start, end = sample['start_s'], sample['end_s']
        rate, latency = sample['rate_mbps'], sample['latency_ms']
        if rate is None or latency is None:
            state = 'unknown'
        elif rate >= thresholds['min_rate_mbps'] and latency <= thresholds['max_latency_ms']:
            state = 'available'
        else:
            state = 'unavailable'
        totals[state] += end - start
        if state == 'unknown':
            if active is not None:
                outages.append(dict(start_s=active, end_s=start, duration_s=start - active,
                                    recovery_confirmed_s=None, censored=True))
            active, recovery_start = None, None
        elif state == 'unavailable':
            if active is None:
                active = start
            recovery_start = None
        elif active is not None:
            if recovery_start is None:
                recovery_start = start
            if end - recovery_start >= thresholds['sustained_recovery_s']:
                outages.append(dict(start_s=active, end_s=recovery_start,
                                    duration_s=recovery_start - active,
                                    recovery_confirmed_s=recovery_start + thresholds['sustained_recovery_s'],
                                    censored=False))
                active, recovery_start = None, None
    if active is not None:
        outages.append(dict(start_s=active, end_s=window[1], duration_s=window[1] - active,
                            recovery_confirmed_s=None, censored=True))
    observed = totals['available'] + totals['unavailable']
    completed = [o['duration_s'] for o in outages if not o['censored']]
    return dict(mode=run['mode'], outcome=run['outcome'], delivered_bytes=run['delivered_bytes'],
                zero_delivery=run['delivered_bytes'] == 0, session_survived=run['session_survived'],
                service_window_s=window[1] - window[0], observed_s=observed,
                available_s=totals['available'], unavailable_s=totals['unavailable'], unknown_s=totals['unknown'],
                availability_window_fraction=totals['available'] / (window[1] - window[0]),
                availability_observed_fraction=totals['available'] / observed if observed else None,
                outage_count=len(outages), outages=outages,
                p50_completed_interruption_s=percentile(completed, .5) if completed else None,
                p95_completed_interruption_s=percentile(completed, .95) if completed else None)


def analyze(data):
    validate(data)
    scenarios = []
    for scenario in data['scenarios']:
        runs = [summarize(r, data['window_s'], data['thresholds']) for r in scenario['runs']]
        by_mode = {r['mode']: r for r in runs}
        comparison = None
        if 'static-backup' in by_mode:
            comparison = {m: (by_mode['static-backup']['available_s'] - r['available_s']) / r['service_window_s']
                          for m, r in by_mode.items() if m in ('single-a', 'single-b')}
        scenarios.append(dict(id=scenario['id'], fault_model=scenario['fault_model'],
                              dependencies=scenario['dependencies'], faults=scenario['faults'], runs=runs,
                              static_backup_minus_single_window_fraction=comparison))
    return dict(version=1, fixture=data['fixture'], window_s=data['window_s'], workload=data['workload'],
                direction=data['direction'], thresholds=data['thresholds'], scenarios=scenarios,
                limitation='Synthetic replay only. No SLA, physical independence, session continuity or speed gate is inferred.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    args = parser.parse_args(argv)
    try:
        result = analyze(json.loads(args.input.read_text()))
    except (OSError, ValueError, ValidationError) as exc:
        print(f'invalid input: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
