"""Validate and split examples by learner or concept family, never row fingerprint."""
from __future__ import annotations
import argparse,hashlib,json,math,random,re
from collections import Counter,defaultdict
from pathlib import Path
from jsonschema import validate
SCHEMA=json.loads((Path(__file__).resolve().parents[1]/'datasets'/'xeno_tutoring_example.schema.json').read_text())
def clean_text(text):
 if not isinstance(text,str):raise ValueError('Message content must be text')
 text=re.sub(r'[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}','<EMAIL>',text,flags=re.I)
 return text.strip()  # preserve mathematical line boundaries

def normalize(raw,index):
 messages=raw.get('messages')
 if messages is None:
  inp=raw.get('input') or {};user=raw.get('student_message') or raw.get('learner_message') or inp.get('learner_answer') or raw.get('prompt') or ''
  assistant=raw.get('response') or raw.get('ideal_response') or raw.get('output') or ''
  messages=[{'role':'user','content':user},{'role':'assistant','content':assistant}]
 messages=[{'role':m['role'],'content':clean_text(m['content'])} for m in messages]
 if len(messages)<2 or messages[-1]['role']!='assistant' or not any(m['role']=='user' for m in messages) or any(not m['content'] for m in messages):raise ValueError('Examples need nonempty learner and final assistant messages')
 source=raw.get('source','unknown');quality=raw.get('quality') or {}
 if source not in {'synthetic_seed','synthetic_generated'} and (raw.get('consent') is not True or quality.get('review_status',raw.get('review_status'))!='approved'):raise ValueError('Real learner data requires current consent and human approval')
 score=float(quality.get('score',raw.get('quality_score',0)))
 if not math.isfinite(score):raise ValueError('Nonfinite quality')
 target=raw.get('target_concept') or raw.get('concept') or 'unknown'
 if target=='unknown':raise ValueError('Missing concept')
 ex={'id':str(raw.get('id',f'normalized-{index:06d}')),'engine':raw.get('engine',raw.get('mode','curious')),'target_concept':target,'messages':messages,'ideal_action':raw.get('ideal_action') or raw.get('task_type') or 'respond','quality':{'score':score,'review_status':quality.get('review_status','synthetic_seed')},'source':source,'consent':raw.get('consent') is True,'hint_effectiveness':None,'group_id':raw.get('group_id') or raw.get('learner_id') or target,'fingerprint':hashlib.sha256(json.dumps(messages,sort_keys=True).encode()).hexdigest()}
 validate(ex,SCHEMA);return ex

def split_key(ex):return str(ex['group_id'])
def prepare(input_path,out_dir,seed=42,min_quality=.65):
 out=Path(out_dir);out.mkdir(parents=True,exist_ok=True);rows=[];seen=set();ids=set();rejected=Counter();total=0
 for i,line in enumerate(Path(input_path).read_text().splitlines()):
  if not line.strip():continue
  total+=1
  try:ex=normalize(json.loads(line),i)
  except (ValueError,KeyError,TypeError) as e:rejected[type(e).__name__]+=1;continue
  if ex['id'] in ids:raise ValueError('Duplicate example ID')
  ids.add(ex['id'])
  if ex['fingerprint'] in seen:rejected['duplicate']+=1;continue
  if ex['quality']['score']<min_quality:rejected['quality']+=1;continue
  seen.add(ex['fingerprint']);rows.append(ex)
 groups=defaultdict(list)
 for ex in rows:groups[split_key(ex)].append(ex)
 keys=sorted(groups);random.Random(seed).shuffle(keys)
 if len(keys)<3:raise ValueError('Need at least three independent groups for train/validation/test')
 n=len(keys);cut1=min(n-2,max(1,int(.8*n)));cut2=min(n-1,max(cut1+1,int(.9*n)))
 buckets={'train':[],'validation':[],'test':[]}
 for i,k in enumerate(keys):buckets['train' if i<cut1 else 'validation' if i<cut2 else 'test'].extend(groups[k])
 for name,data in buckets.items():(out/f'{name}.jsonl').write_text(''.join(json.dumps(ex)+'\n' for ex in data))
 audit={'input_rows':total,'rows':len(rows),'rejected':dict(rejected),'splits':{k:len(v) for k,v in buckets.items()},'groups':{k:sorted({split_key(x) for x in v}) for k,v in buckets.items()},'group_overlap':False,'split_policy':'hold_out_whole_learner_or_concept','engines':dict(Counter(x['engine'] for x in rows)),'source_sha256':hashlib.sha256(Path(input_path).read_bytes()).hexdigest(),'limitations':['Synthetic examples are unreviewed scaffolding, not training efficacy evidence.','Template similarity across concepts still requires audit.','Hint effectiveness values are removed because no learner outcomes support them.']}
 (out/'audit.json').write_text(json.dumps(audit,indent=2));return audit

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--input',required=True);ap.add_argument('--out-dir',required=True);ap.add_argument('--seed',type=int,default=42);ap.add_argument('--min-quality',type=float,default=.65);a=ap.parse_args();print(json.dumps(prepare(a.input,a.out_dir,a.seed,a.min_quality),indent=2))
if __name__=='__main__':main()
