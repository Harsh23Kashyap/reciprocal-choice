"""Read the pinned COPA XML and prepare both causal directions without inference."""
from pathlib import Path
import hashlib, json, xml.etree.ElementTree as ET
R = Path(__file__).resolve().parent

def examples():
    rows = []
    for split in ('dev', 'test'):
        path = R / 'sources/copa-mirror/datasets' / f'copa-{split}.xml'
        for item in ET.parse(path).getroot().findall('item'):
            premise = item.findtext('p')
            choices = [item.findtext('a1'), item.findtext('a2')]
            relation = item.attrib['asks-for']
            assert relation in ('cause', 'effect') and len(premise) > 1
            bridge = ' because' if relation == 'cause' else ' so'
            inverse = ' so' if relation == 'cause' else ' because'
            options = []
            for answer in choices:
                assert answer.endswith('.')
                forward_answer = ' ' + answer[0].lower() + answer[1:]
                reverse_answer = ' ' + premise[0].lower() + premise[1:]
                reverse_prefix = ' ' + answer[0].lower() + answer[1:-1] + inverse
                options.append({
                    'forward': [' ' + premise[:-1] + bridge, forward_answer],
                    'forward_domain': [bridge, forward_answer],
                    'forward_unconditional': [':', forward_answer],
                    'reverse': [reverse_prefix, reverse_answer],
                    'reverse_domain': [inverse, reverse_answer],
                    'reverse_unconditional': [':', reverse_answer],
                })
            rows.append({'id': int(item.attrib['id']), 'split': split,
                         'relation': relation, 'premise': premise, 'choices': choices,
                         'label': int(item.attrib['most-plausible-alternative']) - 1,
                         'options': options})
    assert len(rows) == 1000 and len({r['id'] for r in rows}) == 1000
    return rows

if __name__ == '__main__':
    rows = examples()
    (R/'data').mkdir(exist_ok=True)
    p = R/'data/prepared-private.json'
    p.write_text(json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + '\n')
    manifest = {'rows': 1000, 'dev': 500, 'test': 500,
                'upstream_code': 'ffc22c6352f41ae1519c370564c9f4cb993fed75',
                'dataset_mirror': '0d59e0efc834004be53ba7569a7793ea8fb13741',
                'source_citation': 'Roemmele, Bejan and Gordon (2011), COPA',
                'original_acquisition_failure': 'USC HTTPS certificate expired; verification was not bypassed. Pinned third-party mirror used, not independently byte-matched against inaccessible USC archive.',
                'raw_sha256': {f'copa-{s}.xml': hashlib.sha256((R/'sources/copa-mirror/datasets'/f'copa-{s}.xml').read_bytes()).hexdigest() for s in ('dev','test')},
                'prepared_sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
                'license_boundary': 'Mirror contains no explicit license grant; raw XML/private prepared text stay private. Public app may quote a small attributed hash-selected illustrative subset; full release publishes numeric scores/IDs only.'}
    (R/'DATA_FREEZE.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print('Prepared1000 questions, no model calls or outcome analysis')
