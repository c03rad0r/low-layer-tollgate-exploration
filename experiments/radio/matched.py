"""Fixed FILE-ONLY RF1 accounting replay. No RF, wire, clock or durable storage."""
import argparse
import copy
import json
import sys

from credit import Model


# Loss is injected by absence of receipt; timestamps are synthetic ticks.
# Successful retry, partial ceiling, lost service, expiry and retry cap all share
# exactly this input across the unpaid control and each separately funded tariff.
SCHEDULE = (
    ('purchase', 'p', 'alice', 200),
    ('admit', 'a', 'alice', 32, 3, 0),
    ('admit', 'a', 'alice', 32, 3, 0),
    ('tx', 'a', 1), ('tx', 'a', 2), ('finish', 'a', True),
    ('finish', 'a', True),
    ('admit', 'b', 'alice', 64, 2, 0),
    ('tx', 'b', 3), ('finish', 'b', True),
    ('admit', 'c', 'alice', 80, 3, 0),
    ('tx', 'c', 4), ('tx', 'c', 5), ('finish', 'c', False),
    ('admit', 'd', 'alice', 16, 3, 0), ('tx', 'd', 1001),
    ('admit', 'e', 'alice', 8, 1, 0),
    ('tx', 'e', 1000), ('tx', 'e', 1000), ('finish', 'e', False),
    ('purchase', 'p', 'alice', 200),
    ('settle', 'p', False), ('settle', 'p', True), ('settle', 'p', True),
)


class Unpaid:
    """Independent fixed-schedule queue control; never grants or debits credit.

    This is not a general input API. Only the authored SCHEDULE is executed.
    Purchase/settlement slots are inert so data event positions stay matched.
    """
    def __init__(self):
        self.frames = {}

    def apply(self, action, values):
        if action in ('purchase', 'settle'):
            return 'unbilled_control'
        frame = values[0]
        if action == 'admit':
            if frame in self.frames:
                return 'duplicate'
            _, _, size, attempts, at = values
            self.frames[frame] = dict(size=size, attempts=attempts, at=at,
                                      tx=0, done=False, received=False)
            return 'accepted'
        f = self.frames[frame]
        if action == 'tx':
            if values[1] - f['at'] > 1000:
                f['done'] = True
                return 'expired'
            if f['tx'] == f['attempts']:
                return 'retry_cap'
            f['tx'] += 1
            return 'tx'
        if f['done']:
            return 'duplicate'
        f.update(done=True, received=values[1])
        return 'received' if values[1] else 'refunded_or_released'

    def report(self):
        return dict(purchased=0, settled=0, outstanding=0, credit=0, reserved=0,
                    charged=0, refunds=0,
                    drops=sum(f['done'] and not f['received'] for f in self.frames.values()),
                    tx_attempts=sum(f['tx'] for f in self.frames.values()),
                    received_bytes=sum(f['size'] for f in self.frames.values() if f['received']))


def advance(model, event, totals, step):
    action, *values = event
    before = model.report()
    if isinstance(model, Unpaid):
        outcome = model.apply(action, values)
    else:
        outcome = getattr(model, action)(*values)
    report = model.report()
    if action == 'admit':
        totals['reserved_added'] += report['reserved'] - before['reserved']
    if action in ('tx', 'finish'):
        # Reservation decrease is either a consumed charge or unused release.
        consumed = report['charged'] - before['charged'] + report['refunds'] - before['refunds']
        totals['released'] += before['reserved'] - report['reserved'] - consumed
    report.update(totals)
    assert report['purchased'] == report['credit'] + report['reserved'] + report['charged']
    assert report['purchased'] == report['settled'] + report['outstanding']
    return dict(step=step, outcome=outcome, report=report)


def replay():
    arms = {}
    for tariff in ('unpaid', 'logical', 'attempt', 'airtime'):
        model = Unpaid() if tariff == 'unpaid' else Model(tariff)
        totals = dict(reserved_added=0, released=0)
        trace, checkpoints = [], []
        for step, event in enumerate(SCHEDULE):
            trace.append(advance(model, event, totals, step))
            if tariff != 'unpaid':
                checkpoints.append((model.snapshot(), copy.deepcopy(totals)))
        comparisons = 0
        for index, (snapshot, saved_totals) in enumerate(checkpoints):
            restored = Model.restore(snapshot)
            assert restored.snapshot() == snapshot
            assert restored.report() == {k: v for k, v in trace[index]['report'].items()
                                         if k not in saved_totals}
            # Compare every subsequent outcome/state, not just immediate report.
            for step in range(index + 1, len(SCHEDULE)):
                assert advance(restored, SCHEDULE[step], saved_totals, step) == trace[step]
                assert restored.snapshot() == checkpoints[step][0]
                comparisons += 1
            assert restored.snapshot() == model.snapshot()
        arms[tariff] = dict(trace=trace, final=trace[-1]['report'],
                            checkpoint_count=len(checkpoints),
                            suffix_transition_comparisons=comparisons)
    for arm in arms.values():
        for row, control in zip(arm['trace'], arms['unpaid']['trace']):
            for field in ('tx_attempts', 'received_bytes', 'drops'):
                assert row['report'][field] == control['report'][field]
    return dict(schedule=[list(event) for event in SCHEDULE], arms=arms)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    print(json.dumps(replay(), sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
