"""Register candidates; activation requires passing saved evaluation and review."""
from __future__ import annotations
import argparse,hashlib,json,time
from pathlib import Path

def artifact_sha(path):
 p=Path(path)
 if not p.exists():raise ValueError('Artifact does not exist')
 files=sorted(x for x in p.rglob('*') if x.is_file()) if p.is_dir() else [p]
 if not files:raise ValueError('Artifact is empty')
 h=hashlib.sha256()
 for f in files:
  h.update((f.relative_to(p).as_posix() if p.is_dir() else f.name).encode())
  with f.open('rb') as stream:
   for block in iter(lambda:stream.read(1048576),b''):h.update(block)
 return h.hexdigest()

def register(registry,name,artifact,base_model,metrics,activate=False,review=None):
 report=json.loads(Path(metrics).read_text());digest=artifact_sha(artifact)
 if report.get('version')!='adapter-gates-v1':raise ValueError('Run the versioned adapter evaluator')
 reviewed=json.loads(Path(review).read_text()) if review else {}
 approved=bool(reviewed.get('approved') is True and reviewed.get('reviewer') and reviewed.get('reviewed_at') and reviewed.get('artifact_sha256')==digest and all(reviewed.get(k)==report.get(k) and report.get(k) for k in ['benchmark_sha256','predictions_sha256']))
 gates={'math_correctness':(.95,10),'engine_policy_accuracy':(1.,10),'misconception_accuracy':(.9,10)}
 valid=all(report.get('metrics',{}).get(k,{}).get('items',0)>=n and report['metrics'][k].get('score',0)>=t for k,(t,n) in gates.items()) and report.get('gates_passed') is True
 if activate and not (valid and approved):raise ValueError('Activation requires passing all gates and a hash-matched human review')
 entry={'name':name,'artifact':str(artifact),'artifact_sha256':digest,'base_model':base_model,'registered_at':int(time.time()),'status':'active' if activate else 'candidate','evaluation':{**report,'gates_passed':valid,'human_reviewed':approved},'review':reviewed}
 p=Path(registry);data=json.loads(p.read_text()) if p.exists() else {'schema_version':1,'models':[],'active_model':None}
 if activate:
  for m in data['models']:
   if m.get('status')=='active':m['status']='retired'
  data['active_model']=name
 elif data.get('active_model')==name:data['active_model']=None
 data['models']=[m for m in data['models'] if m['name']!=name]+[entry]
 p.parent.mkdir(parents=True,exist_ok=True);temp=p.with_suffix('.tmp');temp.write_text(json.dumps(data,indent=2));temp.replace(p)
 return entry

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--registry',default='ml/registry/models.json');ap.add_argument('--name',required=True);ap.add_argument('--artifact',required=True);ap.add_argument('--base-model',required=True);ap.add_argument('--metrics',required=True);ap.add_argument('--activate',action='store_true');ap.add_argument('--review');a=ap.parse_args();print(json.dumps(register(**vars(a)),indent=2))
if __name__=='__main__':main()
