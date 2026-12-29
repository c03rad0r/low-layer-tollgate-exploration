"""Frozen R2 schedule replay. Reads one local JSON file; never executes a target."""
import argparse
import itertools
import json
from pathlib import Path
import sys

from jsonschema import ValidationError, validate

MODES = ['direct', 'relay_a', 'relay_b', 'bond']
SCHEMA = {
    'type': 'object', 'additionalProperties': False,
    'properties': {
        'version': {'const': 1}, 'fixture_class': {'const': 'synthetic'},
        'fixture_id': {'type': 'string', 'pattern': '^[a-z][a-z0-9-]{0,39}$'},
        'modes': {'const': MODES},
        'profiles': {'type': 'object', 'additionalProperties': False,
                     'required': ['symmetric', 'asymmetric', 'shared'],
                     'properties': {p: {'type': 'object', 'additionalProperties': False,
                         'required': ['a_mbit_s', 'b_mbit_s', 'a_rtt_ms', 'b_rtt_ms', 'shared_cap_mbit_s'],
                         'properties': {k: {'type': 'number', 'exclusiveMinimum': 0}
                                        for k in ['a_mbit_s', 'b_mbit_s', 'a_rtt_ms', 'b_rtt_ms']} |
                                       {'shared_cap_mbit_s': {'type': ['number', 'null'], 'exclusiveMinimum': 0}}}
                                    for p in ['symmetric', 'asymmetric', 'shared']}},
        'directions': {'const': ['forward', 'reverse']},
        'sessions': {'const': ['s01', 's02']}, 'blocks_per_session': {'const': 10},
        'workload': {'const': {'streams': [1, 4], 'warmup_s': 10, 'duration_s': 60,
                              'sample_interval_s': 1, 'idle_probe_s': 10, 'probe_interval_ms': 100,
                              'client': 'wired', 'target': 'lab-local-fixed-receiver',
                              'encapsulation': 'same-relay-tunnel-except-direct-diagnostic'}},
        'fault_timeline': {'const': [
            {'at_s': 20, 'action': 'primary_loss'}, {'at_s': 30, 'action': 'primary_restore'},
            {'at_s': 40, 'action': 'backup_loss'}, {'at_s': 50, 'action': 'backup_restore'}]},
        **{k: {'type': 'array', 'minItems': 1, 'uniqueItems': True,
               'items': {'type': 'string', 'minLength': 1}}
           for k in ['stop_criteria', 'cleanup', 'capabilities']}
    }
}
SCHEMA['required'] = list(SCHEMA['properties'])


def replay(manifest):
    """Expand paired blocks, keeping fault trials separate from speed samples."""
    validate(manifest, SCHEMA)
    runs = []
    trials = []
    combinations = itertools.product(manifest['profiles'], manifest['directions'],
                                     manifest['workload']['streams'], manifest['sessions'],
                                     range(1, manifest['blocks_per_session'] + 1))
    for ordinal, (profile, direction, streams, session, block) in enumerate(combinations):
        prefix = f"VT-01/{manifest['fixture_id']}/{profile}/{direction}/{streams}-streams/{session}/b{block:02d}"
        common = dict(profile=profile, direction=direction, streams=streams, session=session, block=block)
        offset = ordinal % 4
        for mode in MODES[offset:] + MODES[:offset]:
            runs.append(dict(common, mode=mode, evidence_prefix=f'{prefix}/{mode}', faults=[]))
        trials.append(dict(common, mode='bond', evidence_prefix=f'{prefix}/bond-fault',
                           events=manifest['fault_timeline'], excluded_from_speed_pairs=True))
    return dict(status='PREPARATION ONLY; hardware NOT RUN', manifest=manifest,
                runs=runs, fault_trials=trials,
                capabilities=[dict(capability=c, status='NOT RUN') for c in manifest['capabilities']])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args(argv)
    try:
        result = replay(json.loads(args.manifest.read_text()))
    except (OSError, ValueError, ValidationError) as exc:
        print(f'invalid preparation manifest: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
