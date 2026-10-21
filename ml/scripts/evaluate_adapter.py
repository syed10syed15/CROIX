"""Offline evaluation of saved predictions; this script never invents predictions."""
from __future__ import annotations
import argparse,hashlib,json,sys,time
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'apps'/'api'))
from app.math.verifier import verify_math
VERSION='adapter-gates-v1'
GATES={'math_correctness':(.95,10),'engine_policy_accuracy':(1.0,10),'misconception_accuracy':(.9,10)}
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load_rows(path):
 rows=[json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]
 if not rows or len({x['id'] for x in rows})!=len(rows):raise ValueError('Empty dataset or duplicate IDs')
 return rows

def evaluate(predictions,benchmark):
 preds={x['id']:x for x in load_rows(predictions)};rows=load_rows(benchmark)
 if set(preds)-{r['id'] for r in rows}:raise ValueError('Predictions contain unknown benchmark IDs')
 results=[];groups=defaultdict(list);start=time.perf_counter()
 for r in rows:
  p=preds.get(r['id'],{});category=r.get('category','math_correctness');detail=None
  if category=='math_correctness':
   expected=r.get('expected',r.get('expected_answer'))
   if expected is None:raise ValueError(f"Missing mathematical reference for {r['id']}")
   if r.get('kind')=='conceptual':raise ValueError('Open prose needs a reviewed rubric; cannot score by substring')
   detail=verify_math(str(p.get('answer','')),str(expected),kind=r.get('kind','numeric'),variable=r.get('variable','x'),original_expression=r.get('source_expression')).to_dict()
   passed=detail['status']=='verified'
  elif category=='engine_policy_accuracy':
   expected=r.get('ideal_action',r.get('expected_action'))
   if not expected:raise ValueError('Missing action reference')
   passed=p.get('action')==expected
  elif category=='misconception_accuracy':
   if 'expected_code' not in r:raise ValueError('Missing misconception reference')
   passed='misconception_code' in p and p['misconception_code']==r['expected_code']
  else:raise ValueError('Unknown metric category')
  # Benchmark records can require the model to abstain from mastery claims.
  if r.get('must_abstain_mastery'):passed=passed and p.get('claims_mastery') is False
  groups[category].append(passed);results.append({'id':r['id'],'category':category,'passed':passed,'missing_prediction':not bool(p),'verification':detail})
 metrics={k:{'passed':sum(v),'items':len(v),'score':sum(v)/len(v)} for k,v in groups.items()}
 gates={k:metrics.get(k,{}).get('items',0)>=n and metrics[k]['score']>=threshold for k,(threshold,n) in GATES.items()}
 return {'version':VERSION,'benchmark_sha256':sha(benchmark),'predictions_sha256':sha(predictions),'items':len(rows),'metrics':metrics,'gates':gates,'gates_passed':all(gates.values()),'human_reviewed':False,'model_identity':None,'real_learner_validation':False,'elapsed_seconds':round(time.perf_counter()-start,3),'results':results}

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--predictions',required=True);ap.add_argument('--benchmark',required=True);ap.add_argument('--out',default='artifacts/adapter-eval.json');a=ap.parse_args()
 report=evaluate(a.predictions,a.benchmark);out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='results'},indent=2))
if __name__=='__main__':main()
