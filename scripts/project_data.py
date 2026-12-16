"""Project numeric evidence and four hash-selected attributed illustrations."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[1]
a=json.loads((R/'results/first-analysis.json').read_text());seal=json.loads((R/'SCIENCE_SEAL.json').read_text())
for name,h in seal['files'].items():assert hashlib.sha256((R/name).read_bytes()).hexdigest()==h,name
illustrations=json.loads((R/'data/illustrative-excerpts.json').read_text());excerpts=illustrations['excerpts'];words=illustrations['quoted_words'];assert words<=200
manifest=json.loads((R/'DATA_FREEZE.json').read_text())
payload={**a,'example_ids':illustrations['example_ids'],'excerpts':excerpts,'descriptive_completion':json.loads((R/'results/registered-descriptive-completion.json').read_text()),'source':{split:{'url':f'https://raw.githubusercontent.com/drwiner/COPA/0d59e0efc834004be53ba7569a7793ea8fb13741/datasets/copa-{split}.xml','sha256':manifest['raw_sha256'][f'copa-{split}.xml']} for split in ('dev','test')}}
(R/'site/study.json').write_text(json.dumps(payload,separators=(',',':'))+'\n');print('Projected1000numericcases/fourillustrativequestions',words,'quotedwords; rawXMLnotbundled')
