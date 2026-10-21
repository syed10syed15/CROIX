#!/usr/bin/env python3
from __future__ import annotations
import argparse, hashlib, json, math
from collections import Counter
from pathlib import Path

def entropy(counter: Counter) -> float:
    total=sum(counter.values()) or 1
    return round(-sum((n/total)*math.log2(n/total) for n in counter.values() if n),3)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('file'); ap.add_argument('--output'); args=ap.parse_args()
    rows=[json.loads(x) for x in Path(args.file).read_text(encoding='utf-8').splitlines() if x.strip()]
    engines=Counter(r.get('engine','unknown') for r in rows)
    concepts=Counter(r.get('target_concept') or r.get('concept') or 'unknown' for r in rows)
    actions=Counter(r.get('ideal_action') or r.get('task_type') or 'unknown' for r in rows)
    misconceptions=Counter(r.get('misconception_category','none') for r in rows)
    total=max(1,len(rows)); fingerprints=Counter()
    for r in rows:
        msgs=r.get('messages',[]); raw='|'.join(str(m.get('content','')).lower().strip() for m in msgs)
        fingerprints[hashlib.sha256(raw.encode()).hexdigest()]+=1
    duplicates=sum(n-1 for n in fingerprints.values() if n>1)
    max_concept=max(concepts.values(),default=0)/total; max_engine=max(engines.values(),default=0)/total
    warnings=[]
    if len(engines)<3: warnings.append('Dataset does not cover all three engines.')
    if max_concept>.12: warnings.append('One concept represents more than 12% of examples.')
    if max_engine>.65: warnings.append('One engine represents more than 65% of examples.')
    if duplicates: warnings.append(f'{duplicates} exact dialogue duplicates detected.')
    report={
      'examples':len(rows),'unique_concepts':len(concepts),'engines':dict(engines),'ideal_actions':dict(actions),
      'misconception_categories':dict(misconceptions),'top_concepts':concepts.most_common(15),
      'max_concept_share':round(max_concept,4),'max_engine_share':round(max_engine,4),
      'concept_entropy_bits':entropy(concepts),'engine_entropy_bits':entropy(engines),'duplicates':duplicates,'warnings':warnings
    }
    text=json.dumps(report,indent=2); print(text)
    if args.output: Path(args.output).write_text(text,encoding='utf-8')
if __name__=='__main__': main()
