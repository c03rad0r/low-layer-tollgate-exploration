"""Regenerate public synthetic data and schema (not a collector)."""
import copy
import json
from pathlib import Path

ROOT = Path(__file__).parent


def obj(properties, required=None):
    return {'type': 'object', 'additionalProperties': False, 'properties': properties,
            'required': list(properties) if required is None else required}


def enum(*values):
    return {'enum': list(values)}


number = {'type': 'number', 'minimum': 0}
text = {'type': 'string', 'minLength': 1, 'maxLength': 128}
boolean = {'type': 'boolean'}
status = enum('ok', 'missing', 'stale', 'unsupported')


def measurement(unit):
    return {**obj({'status': status, 'value': {'type': ['number', 'null'], 'minimum': 0},
                   'unit': enum(unit), 'basis': enum('measured', 'estimated'),
                   'method': text, 'age_s': number}),
            'allOf': [{'if': {'properties': {'status': {'const': 'ok'}}},
                       'then': {'properties': {'value': number}},
                       'else': {'properties': {'value': {'type': 'null'}}}}]}


flow = obj({'leg': enum('a', 'b'), 'expected_device': text, 'observed_device': text,
            'expected_address_class': text, 'observed_address_class': text,
            'role': enum('active', 'backup', 'unexpected'), 'status': status,
            'start_bytes': number, 'end_bytes': number, 'reset': boolean,
            'scope': enum('actual-benchmark-socket-direction')})
failure = obj({'kind': enum('primary', 'backup', 'restore', 'correlated'), 'status': status,
               'interruption_s': number, 'survived': boolean, 'recovered_mbps': number})
run = obj({
    'run_id': text, 'block': text, 'session': text, 'profile': text,
    'direction': enum('forward', 'reverse'), 'mode': enum('direct', 'relay-a', 'relay-b', 'bond'),
    'workload': text, 'endpoint': text, 'target': text, 'tunnel': text,
    'wall_time': {'type': 'string', 'format': 'date-time'}, 'monotonic_start_s': number,
    'duration_s': {'type': 'number', 'exclusiveMinimum': 0}, 'clock_alignment': text,
    'goodput': measurement('Mbit/s'), 'loaded_rtt': measurement('ms'),
    'capacity': measurement('Mbit/s'), 'carried': measurement('Mbit/s'),
    'delivered_bytes': number, 'wire_bytes': number,
    'socket': obj({'status': status, 'negotiated': boolean, 'fallback': boolean,
                   'expected_route': text, 'observed_route': text,
                   'subflows': {'type': 'array', 'items': flow, 'maxItems': 2}}),
    'quote': obj({'status': status, 'revision': text, 'unit': enum('wire-bytes/msat'),
                  'scope': enum('server-tunnel'), 'direction': enum('forward', 'reverse'),
                  'bytes_per_msat': {'type': 'number', 'exclusiveMinimum': 0},
                  'meter_bytes': number, 'independent_bytes': number,
                  'buyer_msat': number, 'seller_msat': number, 'refund_msat': number,
                  'rounding_msat': number, 'budget_msat': number, 'authorized': boolean,
                  'control_allowance_bytes': number}),
    'failures': {'type': 'array', 'items': failure},
    'hints': {'type': 'array', 'uniqueItems': True,
              'items': enum('shared-bottleneck', 'asymmetric-rtt', 'mtu', 'cpu', 'capacity-cap')},
})
schema = { '$schema': 'https://json-schema.org/draft/2020-12/schema',
           '$id': 'urn:tollgate:virtual-transport-evidence:1',
           **obj({'version': {'const': 1}, 'fixture': enum('synthetic', 'sanitized'),
                  'source_sha': text, 'artifact_digest': text, 'endpoint_class': text,
                  'scheduler': text, 'topology': text, 'raw_artifact': text,
                  'gates': obj({'min_blocks': {'type': 'integer', 'minimum': 10},
                                'min_sessions': {'type': 'integer', 'minimum': 2},
                                'uplift': number, 'rtt_ratio': number,
                                'max_interruption_s': number, 'min_recovery_mbps': number,
                                'min_primary_events': {'type': 'integer', 'minimum': 2}}),
                  'runs': {'type': 'array', 'minItems': 1, 'items': run}})}
(ROOT / 'evidence-v1.schema.json').write_text(json.dumps(schema, indent=2) + '\n')


def m(value, unit, basis='measured'):
    return dict(status='ok', value=value, unit=unit, basis=basis, method='synthetic-fixed', age_s=0)


data = dict(version=1, fixture='synthetic', source_sha='synthetic-not-a-build',
            artifact_digest='synthetic-not-a-binary', endpoint_class='controlled-host-replay',
            scheduler='synthetic', topology='A--independent-a,b--shared-terminator-B',
            raw_artifact='fixtures/symmetric.json',
            gates=dict(min_blocks=10, min_sessions=2, uplift=.2, rtt_ratio=1.2,
                       max_interruption_s=5, min_recovery_mbps=10, min_primary_events=2), runs=[])
for i in range(10):
    for mode, rate in [('direct', 100), ('relay-a', 100), ('relay-b', 90), ('bond', 150)]:
        flows = [dict(leg=leg, expected_device='device-'+leg, observed_device='device-'+leg,
                      expected_address_class='sanitized-'+leg, observed_address_class='sanitized-'+leg,
                      role='active', status='ok', start_bytes=0, end_bytes=1000,
                      reset=False, scope='actual-benchmark-socket-direction') for leg in ('a', 'b')]
        data['runs'].append(dict(
            run_id=f'synthetic-{i}-{mode}', block=str(i), session=str(i // 5), profile='symmetric',
            direction='forward', mode=mode, workload='one-stream-wired-10s-warmup-2s',
            endpoint='same-terminator', target='same-receiver', tunnel='same-encapsulation',
            wall_time='2026-12-29T00:00:00Z', monotonic_start_s=i*60, duration_s=10,
            clock_alignment='synthetic-single-clock', goodput=m(rate, 'Mbit/s'),
            loaded_rtt=m(11 if mode == 'bond' else 10, 'ms'),
            capacity=m(200, 'Mbit/s', 'estimated'), carried=m(rate, 'Mbit/s'),
            delivered_bytes=rate * 1250000, wire_bytes=rate * 1500000,
            socket=dict(status='ok', negotiated=mode == 'bond', fallback=False,
                        expected_route='b' if mode == 'relay-b' else 'a',
                        observed_route='b' if mode == 'relay-b' else 'a',
                        subflows=flows if mode == 'bond' else [flows[1 if mode == 'relay-b' else 0]]),
            quote=dict(status='ok', revision='fixed-v1', unit='wire-bytes/msat', scope='server-tunnel',
                       direction='forward', bytes_per_msat=1000000, meter_bytes=rate * 1500000,
                       independent_bytes=rate * 1500000, buyer_msat=rate * 1.5, seller_msat=rate * 1.5, refund_msat=0,
                       rounding_msat=0, budget_msat=1000, authorized=True, control_allowance_bytes=0),
            failures=[dict(kind='primary', status='ok', interruption_s=1, survived=True, recovered_mbps=50)] if mode == 'bond' else [],
            hints=[]))
fixtures = ROOT / 'fixtures'
fixtures.mkdir(exist_ok=True)
(fixtures / 'symmetric.json').write_text(json.dumps(data, indent=2) + '\n')
negative = copy.deepcopy(data)
negative['runs'][3]['socket']['fallback'] = True
negative['runs'][7]['socket']['subflows'][1]['role'] = 'backup'
negative['runs'][11]['socket']['observed_route'] = 'wrong'
negative['runs'][15]['socket']['subflows'][1]['reset'] = True
negative['runs'][19]['goodput'].update(status='stale', value=None)
negative['runs'][23]['quote']['buyer_msat'] = 20
negative['runs'][27]['failures'][0]['kind'] = 'correlated'
negative['runs'][31]['hints'] = ['shared-bottleneck', 'asymmetric-rtt']
(fixtures / 'negative.json').write_text(json.dumps(negative, indent=2) + '\n')
(fixtures / 'invalid.json').write_text('{ malformed fixture\n')
