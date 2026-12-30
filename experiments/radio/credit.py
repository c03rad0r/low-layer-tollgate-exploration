"""Finite RF1 synthetic accounting transitions. No authentication, funds or TX."""
import argparse
import copy
import json
from pathlib import Path
import sys


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError('bounded integer')


def identifier(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 40:
        raise ValueError('bounded identity')


class Model:
    def __init__(self, tariff):
        if tariff not in ('logical', 'attempt', 'airtime'):
            raise ValueError('one tariff required')
        self.s = dict(tariff=tariff, grants={}, frames={}, charged=0, refunds=0, drops=0)

    def snapshot(self):
        return copy.deepcopy(self.s)

    @classmethod
    def restore(cls, snapshot):
        """Trusted model checkpoint only, not a public persistence format."""
        model = cls(snapshot['tariff'])
        model.s = copy.deepcopy(snapshot)
        return model

    def purchase(self, payment, key, amount):
        identifier(payment)
        identifier(key)
        integer(amount, 1, 1000)
        grants = self.s['grants']
        if payment in grants:
            if (grants[payment]['key'], grants[payment]['amount']) != (key, amount):
                raise ValueError('payment conflict')
            return 'duplicate'
        if len(grants) == 16:
            return 'journal_full'
        if max(self.report()['outstanding'], self.report()['credit'] + self.report()['reserved']) + amount > 1000:
            return 'exposure_cap'
        grants[payment] = dict(key=key, amount=amount, settled=False)
        return 'granted'

    def local(self):
        return 'local_delivery_unbilled'

    def admit(self, frame, key, size, attempts, at):
        identifier(frame)
        identifier(key)
        integer(size, 1, 255)
        integer(attempts, 1, 3)
        integer(at, 0, 10**9)
        frames = self.s['frames']
        terms = [key, size, attempts, at]
        if frame in frames:
            if frames[frame]['terms'] != terms:
                raise ValueError('frame conflict')
            return 'duplicate'
        if len(frames) == 32:
            return 'journal_full'
        if sum(not f['done'] for f in frames.values()) == 4:
            return 'queue_full'
        unit = 10 if self.s['tariff'] == 'airtime' else 2
        reserve = unit if self.s['tariff'] == 'logical' else unit * attempts
        granted = sum(g['amount'] for g in self.s['grants'].values() if g['key'] == key)
        used = sum(f['cost'] + f['reserved'] for f in frames.values() if f['terms'][0] == key)
        if granted - used < reserve:
            return 'unpaid'
        cost = reserve if self.s['tariff'] == 'logical' else 0
        frames[frame] = dict(terms=terms, unit=unit, reserved=reserve - cost,
                             cost=cost, tx=0, done=False, received=False)
        self.s['charged'] += cost
        return 'accepted'

    def tx(self, frame, at):
        integer(at, 0, 10**9)
        if frame not in self.s['frames'] or self.s['frames'][frame]['done']:
            raise ValueError('not queued')
        f = self.s['frames'][frame]
        if at < f['terms'][3]:
            raise ValueError('clock reversal')
        if at - f['terms'][3] > 1000:
            self.finish(frame, False)
            return 'expired'
        if f['tx'] == f['terms'][2]:
            return 'retry_cap'
        charge = 0 if self.s['tariff'] == 'logical' else f['unit']
        f['reserved'] -= charge
        f['cost'] += charge
        self.s['charged'] += charge
        f['tx'] += 1
        return 'tx'

    def finish(self, frame, received):
        if type(received) is not bool or frame not in self.s['frames']:
            raise ValueError('invalid completion')
        f = self.s['frames'][frame]
        if f['done']:
            return 'duplicate'
        if received and f['tx'] == 0:
            raise ValueError('receipt without TX')
        if not received:
            self.s['drops'] += 1
            if self.s['tariff'] == 'logical':
                self.s['refunds'] += f['cost']
                self.s['charged'] -= f['cost']
                f['cost'] = 0
        f.update(reserved=0, done=True, received=received)
        return 'received' if received else 'refunded_or_released'

    def settle(self, payment, confirmed):
        if type(confirmed) is not bool or payment not in self.s['grants']:
            raise ValueError('unknown settlement')
        g = self.s['grants'][payment]
        if g['settled']:
            return 'duplicate'
        if not confirmed:
            return 'pending'
        g['settled'] = True
        return 'settled'

    def report(self):
        grants = self.s['grants'].values()
        frames = self.s['frames'].values()
        purchased = sum(g['amount'] for g in grants)
        settled = sum(g['amount'] for g in self.s['grants'].values() if g['settled'])
        reserved = sum(f['reserved'] for f in frames)
        return dict(purchased=purchased, settled=settled, outstanding=purchased - settled,
                    credit=purchased - self.s['charged'] - reserved, reserved=reserved,
                    charged=self.s['charged'], refunds=self.s['refunds'], drops=self.s['drops'],
                    tx_attempts=sum(f['tx'] for f in self.s['frames'].values()),
                    received_bytes=sum(f['terms'][1] for f in self.s['frames'].values() if f['received']))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.input.stat().st_size > 65536:
            raise ValueError('input bound')
        data = json.loads(args.input.read_text())
        if set(data) != {'tariff', 'events'} or len(data['events']) > 256:
            raise ValueError('contract')
        model = Model(data['tariff'])
        for action, *values in data['events']:
            if action not in ('purchase', 'admit', 'tx', 'finish', 'settle'):
                raise ValueError('action')
            getattr(model, action)(*values)
    except (OSError, ValueError, TypeError, KeyError):
        print('invalid synthetic RF1 trace', file=sys.stderr)
        return 2
    print(json.dumps(model.report(), sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
