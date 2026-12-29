"""Translate bounded local capture-v1 JSON; never collect or execute commands."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError
import bond_doctor

MAX_BYTES = 1024 * 1024
SCHEMA = Path(__file__).with_name('capture-v1.schema.json')


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key')
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError('non-finite JSON number: ' + value)


def finite_tree(value):
    if isinstance(value, dict):
        for item in value.values():
            finite_tree(item)
    elif isinstance(value, list):
        for item in value:
            finite_tree(item)
    elif isinstance(value, float) and not math.isfinite(value):
        raise ValueError('non-finite number')


def context_digest(context):
    return hashlib.sha256(json.dumps(context, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=True, allow_nan=False).encode('ascii')).hexdigest()


def translate(data):
    finite_tree(data)
    Draft202012Validator(json.loads(SCHEMA.read_text())).validate(data)
    reasons = []
    start, end = data['start_s'], data['end_s']
    if end <= start:
        reasons.append('invalid observation window')
    for name in ('socket', 'route', 'benchmark'):
        item = data[name]
        if item['socket_id'] != data['socket_id'] or item['direction'] != data['direction']:
            reasons.append(name + ': socket/direction association missing')
        if (item['start_s'], item['end_s']) != (start, end):
            reasons.append(name + ': stale or unmatched window')
    flows = data['flows']
    if (len({f['id'] for f in flows}) != len(flows) or len({f['leg'] for f in flows}) != len(flows)
            or len({f['expected_device'] for f in flows}) != len(flows)):
        reasons.append('ambiguous duplicate subflow, leg or intended device')
    for flow in flows:
        if flow['parent_socket'] != data['socket_id'] or flow['direction'] != data['direction']:
            reasons.append('subflow: socket/direction association missing')
        if (flow['start_s'], flow['end_s']) != (start, end):
            reasons.append('subflow: stale or unmatched window')
        if flow['start_bytes'] is None or flow['end_bytes'] is None:
            reasons.append('subflow: missing counters cannot be represented in v1')
    if data['benchmark']['delivered_bytes'] is None:
        reasons.append('missing delivered bytes cannot be represented in v1')
    context = data.get('evidence_context')
    if context is None:
        reasons.append('missing v1 context: identity, wire meter, quote and gates cannot be inferred')
    else:
        bond_doctor.validate(context)
        binding = data.get('context_binding')
        if binding is None or binding['socket_id'] != data['socket_id'] or binding['evidence_sha256'] != context_digest(context):
            reasons.append('missing or mismatched context socket/scope binding')
        if len(context['runs']) != 1:
            reasons.append('v1 context must contain exactly one run')
        else:
            run = context['runs'][0]
            if (run['direction'], run['monotonic_start_s'], run['duration_s']) != (data['direction'], start, end - start):
                reasons.append('v1 context direction/window mismatch')
    result = dict(version=1, status='incomplete', reasons=reasons, evidence=None)
    if reasons:
        return result
    evidence = copy.deepcopy(context)
    run = evidence['runs'][0]
    run['socket'] = dict(status='ok', negotiated=data['socket']['negotiated'],
                         fallback=data['socket']['fallback'], expected_route=data['expected_route'],
                         observed_route=data['route']['device'], subflows=[dict(
                             leg=f['leg'], expected_device=f['expected_device'], observed_device=f['device'],
                             expected_address_class=f['expected_address_class'], observed_address_class=f['address_class'],
                             role=f['role'], status='ok', start_bytes=f['start_bytes'], end_bytes=f['end_bytes'],
                             reset=f['reset'], scope='actual-benchmark-socket-direction') for f in flows])
    delivered = data['benchmark']['delivered_bytes']
    run['delivered_bytes'] = delivered
    run['goodput'] = dict(status='ok', value=delivered * 8 / (end - start) / 1e6,
                          unit='Mbit/s', basis='measured', method='capture-v1 receiver bytes/window', age_s=0)
    latency = data['benchmark']['loaded_rtt_ms']
    run['loaded_rtt'] = dict(status='missing' if latency is None else 'ok', value=latency,
                             unit='ms', basis='measured', method='capture-v1 loaded RTT p95', age_s=0)
    finite_tree(evidence)
    bond_doctor.validate(evidence)
    result.update(status='complete', evidence=evidence)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('--evidence-out', type=Path)
    args = parser.parse_args(argv)
    try:
        with args.capture.open('rb') as source:
            raw = source.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('capture exceeds 1 MiB bound')
        data = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object, parse_constant=invalid_constant)
        result = translate(data)
        result['raw_sha256'] = hashlib.sha256(raw).hexdigest()
        if result['status'] == 'complete' and args.evidence_out is not None:
            if args.evidence_out.resolve() == args.capture.resolve():
                raise ValueError('refusing to overwrite raw capture')
            args.evidence_out.write_text(json.dumps(result['evidence'], indent=2, allow_nan=False) + '\n')
    except (OSError, ValueError, ValidationError, RecursionError) as error:
        print(json.dumps(dict(version=1, status='rejected', reasons=[str(error)], evidence=None)))
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result['status'] == 'complete' else 1


if __name__ == '__main__':
    raise SystemExit(main())
