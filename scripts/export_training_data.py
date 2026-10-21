#!/usr/bin/env python3
"""Export only currently consented, human-approved examples; no prompt/state dumps."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'apps'/'api'))
from app.database import SessionLocal
from app.models import TrainingExample,User
from app.training.quality import deidentify

def export_rows(db,min_quality=.7):
 rows=db.query(TrainingExample).join(User,User.id==TrainingExample.user_id).filter(User.training_opt_in.is_(True),TrainingExample.consented.is_(True),TrainingExample.annotation_status=='approved',TrainingExample.quality_score>=min_quality).order_by(TrainingExample.id)
 result=[]
 for r in rows:
  inp=json.loads(r.input_json);message=inp.get('learner_message') or inp.get('message') or ''
  if not message.strip() or not r.output_text.strip():continue
  result.append({'id':f'approved-{r.id}','engine':r.engine,'target_concept':r.concept_slug or 'unknown','group_id':f'learner-{r.user_id}','source':'consented_live','consent':True,'messages':[{'role':'user','content':deidentify(message)},{'role':'assistant','content':deidentify(r.output_text)}],'ideal_action':r.task_type,'quality':{'score':r.quality_score,'review_status':'approved'}})
 return result

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',default='training/export.jsonl');ap.add_argument('--min-quality',type=float,default=.7);a=ap.parse_args()
 with SessionLocal() as db:rows=export_rows(db,a.min_quality)
 out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(''.join(json.dumps(r)+'\n' for r in rows));print(f'Exported {len(rows)} approved, currently consented examples')
if __name__=='__main__':main()
