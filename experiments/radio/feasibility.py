"""Bounded RF0 byte arithmetic, not an encoding or hardware implementation."""
import argparse
import json
from pathlib import Path
import sys


FIELDS = ('cap', 'overhead', 'payload', 'fragment', 'startup', 'renewal',
          'messages', 'queue_bytes', 'journal_bytes', 'frame_airtime_us')


def ledger(row):
    """Unknown required values never become zero; FIT applies only to supplied inputs."""
    if set(row) != set(FIELDS):
        raise ValueError('fields')
    for key, value in row.items():
        if value is not None and (type(value) is not int or value < 0 or value > 10**9):
            raise ValueError('bounded integer required')
    if row['messages'] == 0:
        raise ValueError('positive message count required')
    if any(row[key] is None for key in FIELDS[:-1]):
        return dict(status='INSUFFICIENT')
    residual = row['cap'] - row['overhead'] - row['fragment']
    if residual <= 0 or row['queue_bytes'] < row['cap'] or row['journal_bytes'] == 0:
        return dict(status='NO_FIT')
    fragments = max(1, (row['payload'] + residual - 1) // residual)
    data = row['payload'] + fragments * (row['overhead'] + row['fragment'])
    total = row['startup'] + row['renewal'] + data * row['messages']
    airtime = row['frame_airtime_us']
    return dict(status='FIT_SYNTHETIC', residual=residual, fragments=fragments,
                data_bytes=data, total_bytes=total, amortized_bytes=total / row['messages'],
                airtime_us=None if airtime is None else airtime * fragments * row['messages'])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    args = parser.parse_args(argv)
    try:
        result = ledger(json.loads(args.input.read_text()))
    except (OSError, ValueError, TypeError):
        print('invalid RF0 input', file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
