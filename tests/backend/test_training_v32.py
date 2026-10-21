import importlib.util,json
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[2]
def module(path):
 spec=importlib.util.spec_from_file_location(Path(path).stem,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
prep=module('ml/scripts/prepare_dataset.py');evaluation=module('ml/scripts/evaluate_adapter.py');registry=module('ml/scripts/register_model.py')
def example(i,**extra):return {'id':str(i),'engine':'curious','target_concept':f'concept-{i}','messages':[{'role':'user','content':f'Question {i}'},{'role':'assistant','content':'Try a step'}],'source':'synthetic_seed','quality':{'score':.8,'review_status':'synthetic_seed'},**extra}
def test_bad_or_unconsented_data_not_accepted():
 for row in [example(1,messages=[{'role':'user','content':'hello'},{'role':'assistant','content':''}]),example(1,source='live',consent=False),example(1,source='live',consent=True)]:
  with pytest.raises(ValueError):prep.normalize(row,0)
def test_splits_hold_out_groups_and_remove_invented_outcomes(tmp_path):
 data=tmp_path/'input.jsonl';rows=[example(i,group_id=f'learner-{i//3}',hint_effectiveness=.9) for i in range(30)];data.write_text(''.join(json.dumps(x)+'\n' for x in rows));report=prep.prepare(data,tmp_path/'out')
 groups=[set(g) for g in report['groups'].values()];assert all(groups[i].isdisjoint(groups[j]) for i in range(3) for j in range(i+1,3))
 for p in (tmp_path/'out').glob('*.jsonl'):assert all(json.loads(x)['hint_effectiveness'] is None for x in p.read_text().splitlines())
def test_evaluator_uses_math_and_exact_actions_not_substrings(tmp_path):
 b=tmp_path/'b.jsonl';p=tmp_path/'p.jsonl'
 b.write_text(json.dumps({'id':'math','expected':'2','kind':'numeric'})+'\n'+json.dumps({'id':'action','category':'engine_policy_accuracy','ideal_action':'hint'})+'\n')
 p.write_text(json.dumps({'id':'math','answer':'12'})+'\n'+json.dumps({'id':'action','action':'do not hint'})+'\n')
 r=evaluation.evaluate(p,b);assert not any(x['passed'] for x in r['results']);assert not r['gates_passed']
 p.write_text(json.dumps({'id':'math','answer':'4/2'})+'\n'+json.dumps({'id':'action','action':'hint'})+'\n');r=evaluation.evaluate(p,b)
 assert all(x['passed'] for x in r['results']) and not r['gates_passed'] # insufficient category coverage

def test_activation_blocks_missing_review_and_failed_gates(tmp_path):
 a=tmp_path/'adapter.safetensors';a.write_bytes(b'test fixture not model weights');m=tmp_path/'metrics.json';m.write_text(json.dumps({'version':'adapter-gates-v1','gates_passed':False}))
 with pytest.raises(ValueError):registry.register(tmp_path/'models.json','candidate',a,'base',m,activate=True)
 entry=registry.register(tmp_path/'models.json','candidate',a,'base',m);assert entry['status']=='candidate';assert json.loads((tmp_path/'models.json').read_text())['active_model'] is None

def test_export_checks_current_consent_and_review(dbuser):
 from app.models import TrainingExample
 exporter=module('scripts/export_training_data.py');db,u=dbuser;u.training_opt_in=True
 db.add(TrainingExample(user_id=u.id,engine='curious',task_type='hint',concept_slug='factoring',input_json=json.dumps({'learner_message':'My answer is x+2'}),output_text='Check the product.',quality_score=.9,consented=True,annotation_status='pending'));db.flush()
 assert exporter.export_rows(db)==[]
 row=db.query(TrainingExample).one();row.annotation_status='approved';assert len(exporter.export_rows(db))==1
 u.training_opt_in=False;assert exporter.export_rows(db)==[]
