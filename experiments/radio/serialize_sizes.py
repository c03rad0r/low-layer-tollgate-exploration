"""Serialize explicitly invalid, nonspendable legacy NUT-00 shape fixtures only."""
import base64
import json
import cbor2


def sizes():
    secret = json.dumps(['P2PK', {'nonce': '0' * 64, 'data': '02' + '0' * 64}],
                        separators=(',', ':'))
    proof = dict(a=1, s=secret, c=bytes(33),
                 d=dict(e=bytes(32), s=bytes(32), r=bytes(32)),
                 w=json.dumps({'signatures': ['0' * 128]}, separators=(',', ':')))
    token = dict(m='https://mint.invalid', u='sat', t=[dict(i=bytes(8), p=[proof])])
    raw = cbor2.dumps(token)
    return dict(secret_utf8=len(secret.encode()), witness_utf8=len(proof['w'].encode()),
                cbor=len(raw), crawB=len(raw) + 5,
                cashuB=len(base64.urlsafe_b64encode(raw).rstrip(b'=')) + 6)


if __name__ == '__main__':
    print(json.dumps(sizes(), sort_keys=True))
