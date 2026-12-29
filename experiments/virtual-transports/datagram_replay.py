"""Bounded file-only synthetic datagram deadline replay; never a transport benchmark."""
import argparse
import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator, ValidationError

SCHEMA = Path(__file__).with_name('datagram-v1.schema.json')
MAX_INPUT_BYTES = 4_000_000


def covered(intervals, start, end):
    return any(a <= start and end <= b for a, b in intervals)


def validate(data):
    try:
        json.dumps(data, allow_nan=False)
    except ValueError as exc:
        raise ValidationError('non-finite number') from exc
    Draft202012Validator(json.loads(SCHEMA.read_text())).validate(data)
    sends = data['sends']
    if len({s['seq'] for s in sends}) != len(sends):
        raise ValidationError('duplicate send ID')
    if any(b['at_ms'] <= a['at_ms'] for a, b in zip(sends, sends[1:])):
        raise ValidationError('send times must strictly increase')
    if {r['mode'] for r in data['runs']} != {'datagram-baseline', 'ordered-stream'}:
        raise ValidationError('exactly one run per mode required')
    by_id = {s['seq']: s for s in sends}
    for run in data['runs']:
        intervals = run['observed_ms']
        if any(b <= a for a, b in intervals) or any(b[0] <= a[1] for a, b in zip(intervals, intervals[1:])):
            raise ValidationError('observation intervals must be positive, disjoint and ordered')
        for name in ('arrivals', 'queue_samples'):
            events = run[name]
            if any(b['at_ms'] < a['at_ms'] for a, b in zip(events, events[1:])):
                raise ValidationError('events must be timestamp ordered')
            for event in events:
                if not covered(intervals, event['at_ms'], event['at_ms']):
                    raise ValidationError('event outside observation')
        for event in run['arrivals']:
            if event['seq'] not in by_id or event['at_ms'] < by_id[event['seq']]['at_ms']:
                raise ValidationError('unknown ID or arrival before send')


def summarize(data, run):
    sends, limits = data['sends'], data['ceilings']
    ranks = {s['seq']: i for i, s in enumerate(sends)}
    first, duplicates, reordered, high = {}, 0, 0, -1
    for event in run['arrivals']:
        seq = event['seq']
        if seq in first:
            duplicates += 1
        else:
            first[seq] = event['at_ms']
            rank = ranks[seq]
            reordered += rank < high
            high = max(high, rank)
    counts = dict(on_time=0, late=0, not_observed_by_deadline=0, unknown=0)
    outcomes, recoveries = [], []
    missed, recovering, previous = None, None, None
    latest, censored = None, False
    for send in sends:
        at, seq = send['at_ms'], send['seq']
        deadline = at + data['deadline_ms']
        arrival = first.get(seq)
        if not covered(run['observed_ms'], at, deadline):
            state = 'unknown'
        elif arrival is None:
            state = 'not_observed_by_deadline'
        elif arrival <= deadline:
            state = 'on_time'
        else:
            state = 'late'
        counts[state] += 1
        outcomes.append(dict(seq=seq, deadline_ms=deadline, first_arrival_ms=arrival, state=state))
        if missed is not None and not covered(run['observed_ms'], missed, max(deadline, latest or 0)):
            censored = True
            missed, recovering = None, None
        if state == 'unknown':
            censored = True
            missed, recovering = None, None
        elif state != 'on_time':
            if missed is None:
                missed = deadline
            recovering = None
        elif missed is not None:
            if recovering is None or at - previous > limits['max_send_gap_ms'] or not covered(run['observed_ms'], recovering, arrival):
                recovering = at
                latest = arrival
            latest = max(latest, arrival)
            if at - recovering >= limits['recovery_hold_ms']:
                recoveries.append(dict(first_missed_deadline_ms=missed, recovered_send_ms=recovering,
                                       confirmed_ms=latest, interruption_ms=latest - missed))
                missed, recovering = None, None
        previous = at
    # Include censored edge gaps, never bridge an observation hole or idle load gap.
    times = sorted(first.values())
    gaps = []
    # Continuous loaded intervals must not split a stall at each send boundary.
    loaded = []
    for send in sends:
        end = send['at_ms'] + limits['max_send_gap_ms']
        if loaded and send['at_ms'] <= loaded[-1][1]:
            loaded[-1][1] = end
        else:
            loaded.append([send['at_ms'], end])
    loaded[-1][1] = sends[-1]['at_ms'] + data['deadline_ms']
    for left, right in run['observed_ms']:
        for start, end in loaded:
            a, b = max(left, start), min(right, end)
            if a < b:
                points = [a] + [t for t in times if a < t < b] + [b]
                gaps.extend(y - x for x, y in zip(points, points[1:]))
    gap = max(gaps, default=None)
    queue = max((s['bytes'] for s in run['queue_samples']), default=None)
    rejected = (counts['late'] + counts['not_observed_by_deadline'] > limits['max_late'] or
                (gap is not None and gap > limits['max_gap_ms']) or
                (queue is not None and queue > limits['max_queue_bytes']) or
                any(r['interruption_ms'] > limits['max_recovery_ms'] for r in recoveries))
    insufficient = censored or counts['unknown'] > 0 or queue is None or gap is None or missed is not None
    verdict = 'REJECT' if rejected else 'INSUFFICIENT' if insufficient else 'PASS_SYNTHETIC'
    return dict(mode=run['mode'], counts=counts, outcomes=outcomes, duplicates=duplicates,
                reordered=reordered, longest_observed_delivery_gap_ms=gap, queue_peak_bytes=queue,
                recoveries=recoveries, recovery_censored=censored,
                unrecovered_first_miss_ms=missed, verdict=verdict)


def analyze(data):
    validate(data)
    return dict(schema_version='vt-datagram-result-v1', run_id=data['run_id'],
                sends=len(data['sends']), runs=[summarize(data, r) for r in data['runs']],
                limitation='Synthetic measurement replay only; not loss, real transport performance or an SLA.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    args = parser.parse_args(argv)
    try:
        with args.input.open('rb') as source:
            raw = source.read(MAX_INPUT_BYTES + 1)
        if len(raw) > MAX_INPUT_BYTES:
            raise ValidationError('input exceeds 4000000 bytes')
        result = analyze(json.loads(raw))
    except (OSError, ValueError, ValidationError, RecursionError):
        print('invalid input: unreadable, malformed or outside vt-datagram-v1 bounds', file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
