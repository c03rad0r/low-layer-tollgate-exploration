"""RF3 trusted synthetic quotes, no steering, routing or bond actuators."""
import argparse
import json
from pathlib import Path
import sys
from credit import integer, identifier


FIELDS = {'name', 'unit', 'price', 'valid_until', 'credit', 'healthy', 'authorized',
          'retry_cap', 'predicted_attempts', 'actual_attempts', 'delivered_bytes'}


def select(offers, now, cap, fixed, price_aware):
    integer(now, 0, 10**9)
    integer(cap, 0, 1000)
    identifier(fixed)
    if type(price_aware) is not bool or not isinstance(offers, list) or len(offers) > 16:
        raise ValueError('bounded policy')
    eligible = []
    names = set()
    for q in offers:
        if set(q) != FIELDS:
            raise ValueError('quote fields')
        identifier(q['name'])
        if q['name'] in names:
            raise ValueError('duplicate quote')
        names.add(q['name'])
        for field in ('valid_until', 'credit', 'delivered_bytes'):
            integer(q[field], 0, 10**9)
        for field in ('healthy', 'authorized'):
            if type(q[field]) is not bool:
                raise ValueError('known eligibility')
        integer(q['retry_cap'], 1, 3)
        integer(q['actual_attempts'], 0, q['retry_cap'])
        integer(q['predicted_attempts'], 1, q['retry_cap'])
        if q['price'] is None or q['unit'] != 'attempt':
            continue
        integer(q['price'], 1, 1000)
        ceiling = q['price'] * q['retry_cap']
        if (q['valid_until'] <= now or not q['healthy'] or not q['authorized']
                or ceiling > min(cap, q['credit'])):
            continue
        if price_aware or q['name'] == fixed:
            eligible.append(q)
    if not eligible:
        return dict(selected=None, reason='no_eligible_authorized_quote')
    chosen = min(eligible, key=lambda q: q['price'] * q['predicted_attempts'])
    reserved = chosen['price'] * chosen['retry_cap']
    charged = chosen['price'] * chosen['actual_attempts']
    size = chosen['delivered_bytes']
    return dict(selected=chosen['name'], reserved=reserved, charged=charged,
                released=reserved - charged, zero_delivery=size == 0,
                predicted_spend_per_byte=None if size == 0 else chosen['price'] * chosen['predicted_attempts'] / size,
                actual_spend_per_byte=None if size == 0 else charged / size)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.input.stat().st_size > 65536:
            raise ValueError('input bound')
        result = select(**json.loads(args.input.read_text()))
    except (OSError, ValueError, TypeError, KeyError):
        print('invalid synthetic RF3 quotes', file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
