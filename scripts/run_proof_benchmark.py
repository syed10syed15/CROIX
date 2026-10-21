#!/usr/bin/env python3
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'apps'/'api'))
from app.proofs.service import ProofService
rows=[json.loads(x) for x in (ROOT/'benchmarks'/'proof_v1.jsonl').read_text().splitlines() if x.strip()]
s=ProofService(); results=[]
for r in rows:
    got=s.verify(theorem=r['theorem'],proof=r['proof'],adapter=r['adapter'])
    results.append({'id':r['id'],'ok':got.passed==r['expected_pass'],'actual':got.passed,'expected':r['expected_pass'],'adapter':got.adapter,'status':got.status})
report={'items':len(results),'passed':sum(x['ok'] for x in results),'score':sum(x['ok'] for x in results)/max(1,len(results)),'results':results}
(ROOT/'artifacts').mkdir(exist_ok=True);(ROOT/'artifacts'/'proof-benchmark.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));raise SystemExit(0 if all(x['ok'] for x in results) else 2)
