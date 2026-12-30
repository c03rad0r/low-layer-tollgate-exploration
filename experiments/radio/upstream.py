"""RF2 finite synthetic upstream reservation arithmetic, no purchasing API."""
import argparse
import json
from pathlib import Path
import sys
from credit import integer


FIELDS = {'customer_credit', 'upstream_credit', 'pool', 'reserve', 'downstream_price',
          'upstream_price', 'requests', 'upstream_up', 'scopes'}


def compare(data):
    if set(data) != FIELDS or data['scopes'] != ['link-ab', 'link-bc']:
        raise ValueError('distinct link scopes required; e2e unsupported')
    if len(data['customer_credit']) != 2 or len(data['upstream_credit']) != 2:
        raise ValueError('two customers')
    for value in data['customer_credit'] + data['upstream_credit'] + [data['pool'], data['reserve']]:
        integer(value, 0, 1000)
    for value in (data['downstream_price'], data['upstream_price']):
        integer(value, 1, 1000)
    if data['pool'] != sum(data['upstream_credit']):
        raise ValueError('matched upstream endowment')
    if len(data['requests']) > 256 or len(data['requests']) != len(data['upstream_up']):
        raise ValueError('bounded matched schedule')
    for customer, up in zip(data['requests'], data['upstream_up']):
        integer(customer, 0, 1)
        if type(up) is not bool:
            raise ValueError('known health required')
    result = {}
    for mode in ('direct', 'pooled', 'customer_tabs'):
        down = list(data['customer_credit'])
        tabs = list(data['upstream_credit'])
        pool = data['pool']
        outcomes = []
        refund = 0
        for customer, up in zip(data['requests'], data['upstream_up']):
            available = pool if mode == 'pooled' else tabs[customer]
            reserve = 0 if mode == 'direct' else data['reserve']
            if down[customer] < data['downstream_price']:
                outcomes.append('downstream_exhausted')
            elif not up:
                outcomes.append('retry_after')
                refund += data['downstream_price']
            elif available - reserve < data['upstream_price']:
                outcomes.append('upstream_exhausted')
            else:
                down[customer] -= data['downstream_price']
                if mode == 'pooled':
                    pool -= data['upstream_price']
                else:
                    tabs[customer] -= data['upstream_price']
                outcomes.append('served')
        remaining = pool if mode == 'pooled' else sum(tabs)
        result[mode] = dict(outcomes=outcomes, downstream_remaining=down,
                            upstream_remaining=pool if mode == 'pooled' else tabs,
                            stranded_upstream=remaining, refund_due=refund,
                            downstream_charged=sum(data['customer_credit']) - sum(down),
                            upstream_charged=data['pool'] - remaining)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.input.stat().st_size > 65536:
            raise ValueError('input bound')
        result = compare(json.loads(args.input.read_text()))
    except (OSError, ValueError, TypeError, KeyError):
        print('invalid synthetic RF2 trace', file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
