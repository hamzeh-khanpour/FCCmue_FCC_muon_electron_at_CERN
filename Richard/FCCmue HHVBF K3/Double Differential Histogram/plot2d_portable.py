"""Offline portability adapter for the CERN P80 v1.0 delivery (EOS path fix).
Do not change the original source or data manifests; compute POSIX-style keys.
"""
import argparse
import json
import math
from pathlib import Path
import joint

EXPECTED_UPSTREAM = '588b1718cfe79da52c2e92b922ce1fec438854ab41c4a482ff389a83386cc14d'
EXPECTED_JOINT = '042089a22fc6a374b2096c35160981ee9ead9596b9d7c0b613810afd95c225cc'


def require(ok, message):
    if not ok:
        raise SystemExit('STOP: ' + message)


def configure_signature():
    root = joint.ROOT / 'upstream'
    paths = [root / 'config' / (n + '.json') for n in ('physics', 'cuts', 'binning')]
    paths += [root / 'fccmue' / n for n in ('analysis.py', 'kinematics.py', 'lhe_reader.py', 'common.py')]
    canonical = joint.digest_obj({p.relative_to(root).as_posix(): joint.sha(p) for p in paths})
    print('Native upstream signature:   ', joint.analysis_signature())
    print('Portable upstream signature: ', canonical)
    require(canonical == EXPECTED_UPSTREAM, 'Original upstream source differs from CERN release.')
    joint.analysis_signature = lambda: canonical
    computed = joint.signature()
    print('Portable joint signature:    ', computed)
    require(computed == EXPECTED_JOINT, 'Joint source differs from the CERN path-fixed release.')
    return canonical, computed


def check_delivery(data, canonical, computed):
    m = json.loads((data / 'manifest.json').read_text(encoding='utf-8'))
    print('Manifest joint signature:    ', m['joint_signature'])
    require(m['status'] == 'COMPLETE' and m['joint_signature'] == computed, 'Incompatible or incomplete manifest.')
    require(m['source_manifest']['joint_signature'] == computed, 'Source manifest signature mismatch.')
    expected = {j['id']: j for j in joint.grid() if j['energy'] == 'E1' and j['pol'] == 80}
    records = m['records']
    require(len(records) == len(expected) == 46, 'Expected exactly 46 baseline records.')
    seen = set()
    events = 0
    for r in records:
        j = r['job']
        jid = j['id']
        require(jid in expected and j == expected[jid] and jid not in seen, 'Job identity mismatch: ' + jid)
        seen.add(jid)
        f = data / r['file']
        require(joint.sha(f) == r['sha256'], 'NPZ checksum mismatch: ' + jid)
        md = joint.meta(joint.read_npz(f))
        require(md['job'] == j and md['status'] == 'PASS', 'Invalid NPZ metadata: ' + jid)
        require(md['joint_signature'] == computed and md['source_analysis_signature'] == canonical, 'NPZ signature mismatch: ' + jid)
        require(md['production_payload_sha256'] == r['production_payload_sha256'], 'Production archive provenance mismatch: ' + jid)
        require(md['archived_1d_closure'] is True and md['total'][0] == 100000, 'Event count or original 1D closure mismatch: ' + jid)
        require(math.isfinite(md['sigma_fb']) and md['sigma_fb'] > 0, 'Invalid physical rate: ' + jid)
        events += int(md['total'][0])
    require(seen == set(expected) and events == 4600000, 'Incomplete grid or event count.')
    print('PASS: 46/46 samples, 46/46 archived closures, 4,600,000 events.')
    print('PASS: All NPZ SHA-256 checksums and software signatures verified.')


def main():
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument('--data', required=True, type=Path)
    p.add_argument('--check-only', action='store_true')
    a, _ = p.parse_known_args()
    canonical, computed = configure_signature()
    check_delivery(a.data, canonical, computed)
    if not a.check_only:
        import plot2d
        plot2d.main()


if __name__ == '__main__':
    main()
