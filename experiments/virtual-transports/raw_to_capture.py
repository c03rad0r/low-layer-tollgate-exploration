"""Bounded offline saved JSON importer. No collection, commands or socket inference."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError
import capture_to_evidence as c


def schema():
    return json.loads(Path(__file__).with_name('raw-bundle-v1.schema.json').read_text())


def decode(raw):
    value = json.loads(raw, object_pairs_hook=c.unique_object, parse_constant=c.invalid_constant)
    c.finite_tree(value)
    return value


def checked(value, contract):
    Draft202012Validator(contract).validate(value)


def receiver_schema():
    number = {'type': 'number', 'minimum': 0, 'maximum': 1e12}
    return {'type': 'object', 'required': ['start', 'end', 'seconds', 'bytes', 'sender'],
            'properties': dict(start=number, end=number, seconds=number,
                               bytes={'type': 'integer', 'minimum': 0, 'maximum': 9007199254740991},
                               sender={'type': 'boolean'})}


def translate(bundle):
    c.finite_tree(bundle)
    checked(bundle, schema())
    sources = {}
    values = {}
    for name, profile, version in [('route', 'iproute2-6.1-route-get-json', 'iproute2-6.1.0'),
                                    ('benchmark', 'iperf3-3.12-tcp-json', 'iperf 3.12')]:
        source = bundle[name]
        if (source['profile'], source['version']) != (profile, version):
            raise ValueError('unsupported ' + name + ' profile/version')
        encoded = source['output'].encode('utf-8')
        sources[name] = dict(sha256=hashlib.sha256(encoded).hexdigest(), bytes=len(encoded),
                             profile=profile, version=version)
        values[name] = decode(source['output'])
    route = values['route']
    checked(route, {'type': 'array', 'minItems': 1, 'maxItems': 1, 'items': {
        'type': 'object', 'required': ['dev'],
        'not': {'anyOf': [{'required': [key]} for key in ('multipath', 'nexthops', 'nhid', 'error', 'deleted')]}, 
        'properties': {'dev': {'type': 'string', 'minLength': 1, 'maxLength': 128},
                       'type': {'const': 'unicast'}}}})
    benchmark = values['benchmark']
    checked(benchmark, {'type': 'object', 'required': ['start', 'end'],
                        'not': {'required': ['error']}})
    start, end = benchmark['start'], benchmark['end']
    checked(start, {'type': 'object', 'required': ['version', 'test_start', 'connected'],
        'properties': {'version': {'const': 'iperf 3.12'},
                       'connected': {'type': 'array', 'minItems': 1, 'maxItems': 1,
                                     'items': {'type': 'object', 'required': ['socket'],
                                               'properties': {'socket': {'type': 'integer', 'minimum': 0}}}},
                       'test_start': {'type': 'object',
                           'required': ['protocol', 'num_streams', 'omit', 'reverse'],
                           'properties': {'protocol': {'const': 'TCP'}, 'num_streams': {'const': 1},
                                          'omit': {'const': 0}, 'reverse': {'enum': [0, 1], 'type': 'integer'},
                                          'bidirectional': {'const': 0}}}}})
    checked(end, {'type': 'object', 'required': ['sum_received', 'streams'], 'properties': {
        'sum_received': receiver_schema(), 'streams': {'type': 'array', 'minItems': 1, 'maxItems': 1,
            'items': {'type': 'object', 'required': ['receiver'], 'properties': {'receiver': {
                **receiver_schema(), 'required': ['socket', *receiver_schema()['required']],
                'properties': {**receiver_schema()['properties'], 'socket': {'type': 'integer', 'minimum': 0}}}}}}}})
    reasons = []
    result = dict(version=1, status='incomplete', reasons=reasons, sources=sources, capture=None,
                  diagnostics=dict(route_basis='lookup-prediction-only',
                                   egress_basis='independent-observations-only', clock=bundle['clock']))
    observations = bundle['observations']
    if observations is None:
        reasons.append('socket negotiation/association unavailable; ss text unsupported')
        return result
    capture = copy.deepcopy(observations)
    capture['provenance'] = copy.deepcopy(bundle['provenance'])
    capture['provenance']['raw_sources'] = [dict(source=name, command=bundle[name]['command'],
        version=bundle[name]['version'], output=bundle[name]['output']) for name in ('route', 'benchmark')]
    capture['route'] = {key: bundle['route'][key] for key in ('socket_id', 'direction', 'start_s', 'end_s')}
    capture['route']['device'] = route[0]['dev']
    capture['benchmark'] = {key: bundle['benchmark'][key] for key in ('socket_id', 'direction', 'start_s', 'end_s')}
    summary = end['sum_received']
    capture['benchmark'].update(delivered_bytes=summary['bytes'], loaded_rtt_ms=None)
    checked(capture, json.loads(c.SCHEMA.read_text()))
    if capture['end_s'] <= capture['start_s']:
        reasons.append('invalid observation window')
    for name in ('route', 'benchmark'):
        if any(capture[name][key] != capture[key] for key in ('socket_id', 'direction', 'start_s', 'end_s')):
            reasons.append(name + ': unmatched socket/direction/window')
    receiver = end['streams'][0]['receiver']
    if (summary['start'], summary['end'], summary['seconds']) != (0, capture['end_s'] - capture['start_s'], capture['end_s'] - capture['start_s']):
        reasons.append('benchmark: unmatched relative receiver window')
    if any(receiver[key] != summary[key] for key in ('start', 'end', 'seconds', 'bytes', 'sender')):
        reasons.append('benchmark: ambiguous receiver summary')
    if receiver['socket'] != start['connected'][0]['socket']:
        reasons.append('benchmark: ambiguous process-local socket')
    if summary['sender'] != (start['test_start']['reverse'] == 0):
        reasons.append('benchmark: not a matching client-side summary')
    if start['test_start']['reverse'] != int(capture['direction'] == 'reverse'):
        reasons.append('benchmark: unmatched direction')
    if not reasons:
        result.update(status='normalized', capture=capture)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('--capture-out', type=Path)
    args = parser.parse_args(argv)
    try:
        with args.bundle.open('rb') as source:
            raw = source.read(c.MAX_BYTES + 1)
        if len(raw) > c.MAX_BYTES:
            raise ValueError('bundle exceeds 1 MiB bound')
        result = translate(decode(raw.decode('utf-8')))
        result['bundle_sha256'] = hashlib.sha256(raw).hexdigest()
        if result['status'] == 'normalized' and args.capture_out is not None:
            if args.capture_out.resolve() == args.bundle.resolve():
                raise ValueError('refusing to overwrite source bundle')
            args.capture_out.write_text(json.dumps(result['capture'], indent=2, allow_nan=False) + '\n')
    except (OSError, ValueError, ValidationError, RecursionError) as error:
        print(json.dumps(dict(version=1, status='rejected', reasons=[str(error)], capture=None)))
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result['status'] == 'normalized' else 1


if __name__ == '__main__':
    raise SystemExit(main())
