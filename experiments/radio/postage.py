"""VT-04 bounded synthetic receipt/settlement oracle, not conditional ecash."""
import argparse
import copy
import json
from pathlib import Path
import sys
from credit import integer, identifier


class Postage:
    def __init__(self):
        self.rows = {}

    def snapshot(self):
        return copy.deepcopy(self.rows)

    @classmethod
    def restore(cls, snapshot):
        model = cls()
        model.rows = copy.deepcopy(snapshot)
        return model

    def lock(self, transfer, recipient, commitment, quote, expiry, amount):
        for value in (transfer, recipient, commitment, quote):
            identifier(value)
        integer(expiry, 1, 10**9)
        integer(amount, 1, 1000)
        terms = dict(transfer=transfer, recipient=recipient, commitment=commitment,
                     quote=quote, expiry=expiry)
        if transfer in self.rows:
            if self.rows[transfer]['terms'] != terms or self.rows[transfer]['amount'] != amount:
                raise ValueError('conflicting lock')
            return 'duplicate'
        if len(self.rows) == 16:
            return 'journal_full'
        if self.report()['locked'] + amount > 1000:
            return 'exposure_cap'
        self.rows[transfer] = dict(terms=terms, amount=amount, accepted=False, state='locked')
        return 'locked'

    def accept(self, receipt, at):
        integer(at, 0, 10**9)
        if set(receipt) != {'transfer', 'recipient', 'commitment', 'quote', 'expiry', 'verified'}:
            raise ValueError('receipt fields')
        row = self.rows.get(receipt['transfer'])
        terms = {key: value for key, value in receipt.items() if key != 'verified'}
        if (row is None or terms != row['terms'] or receipt['verified'] is not True
                or at >= row['terms']['expiry'] or row['state'] != 'locked'):
            return 'rejected'
        if row['accepted']:
            return 'duplicate'
        row['accepted'] = True
        return 'accepted'

    def settle(self, transfer, confirmed, at):
        integer(at, 0, 10**9)
        if type(confirmed) is not bool or transfer not in self.rows:
            raise ValueError('settlement')
        row = self.rows[transfer]
        if row['state'] != 'locked':
            return 'duplicate'
        if row['accepted']:
            if not confirmed:
                return 'pending'
            row['state'] = 'paid'
        elif at >= row['terms']['expiry']:
            row['state'] = 'refunded'
        else:
            return 'pending'
        return row['state']

    def report(self):
        result = {state: sum(r['amount'] for r in self.rows.values() if r['state'] == state)
                  for state in ('locked', 'paid', 'refunded')}
        return dict(result, total=sum(result.values()))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.input.stat().st_size > 65536:
            raise ValueError('input bound')
        events = json.loads(args.input.read_text())
        if not isinstance(events, list) or len(events) > 256:
            raise ValueError('event bound')
        model = Postage()
        for action, *values in events:
            if action not in ('lock', 'accept', 'settle'):
                raise ValueError('action')
            getattr(model, action)(*values)
    except (OSError, ValueError, TypeError, KeyError):
        print('invalid synthetic postage trace', file=sys.stderr)
        return 2
    print(json.dumps(model.report(), sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
