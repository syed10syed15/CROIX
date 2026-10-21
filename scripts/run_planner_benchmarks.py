#!/usr/bin/env python3
"""Independent synthetic scenarios through the real turn/DB/verifier pipeline.

Always offline. Expected labels are not model predictions. No learner records or
operator credentials are read; every scenario gets a fresh temporary database.
"""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'apps/api'))
os.environ.update(APP_ENV='test', LLM_PROVIDER='mock', GROQ_API_KEY='', GEMINI_API_KEY='',
                  OPENAI_API_KEY='', REDIS_URL='', ALLOW_DEMO_USER='true')


def run() -> dict:
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.database import Base
    from app.main import execute_chat
    from app.models import User, Evidence, DiagnosticAttempt
    from app.schemas import ChatIn
    from app.learner.evidence_engine import learner_states
    dataset = ROOT / 'benchmarks/planner_cases_v1.json'
    cases = json.loads(dataset.read_text())
    results = []
    with tempfile.TemporaryDirectory(prefix='xeno-planner-benchmark-') as tmp:
        for case in cases['cases']:
            started = time.perf_counter()
            engine = create_engine('sqlite:///' + str(Path(tmp) / (case['id'] + '.db')))
            Base.metadata.create_all(engine)
            actual, checks, error = {}, {}, None
            try:
                with Session(engine, expire_on_commit=False) as db:
                    user = User(email='synthetic@example.invalid', password_hash='unused'); db.add(user); db.flush()
                    reply = asyncio.run(execute_chat(db, user.id, ChatIn(message=case['message'], mode=case['mode'],
                        target_concept=case['target'],request_id=str(uuid.uuid4()))))
                    plan = reply['engine_metadata']['planner']
                    evidence = list(db.query(Evidence).filter_by(user_id=user.id,accepted=True))
                    attempt = db.query(DiagnosticAttempt).filter_by(status='pending').first()
                    actual = {'target':reply['target_concept_slug'],'focus':plan['focus_concept'],'action':plan['selected_action'],
                        'minutes':plan['minutes_remaining'],'accepted':len(evidence),'signals':[e.signal for e in evidence],
                        'evidence_ids':[e.id for e in evidence],'reason':plan['reason'],
                        'new_probe':attempt.prompt if attempt else None,
                        'state':learner_states(db,user.id)[case['target']],
                        'provider':reply['delivery']['provider']}
                    checks = {'target_preserved':actual['target']==case['target'],
                        'action_allowed':actual['action'] in case['actions'],
                        'evidence_count':len(evidence)==case['accepted'],
                        'productive_reply':bool(reply['reply']) and 'no more unused' not in reply['reply'].lower()}
                    if 'signal' in case: checks['signal']=case['signal'] in actual['signals']
                    if 'minutes' in case: checks['minutes']=actual['minutes']==case['minutes']
            except Exception as exc:
                error = type(exc).__name__
            finally:
                engine.dispose()
            results.append({'case':case['id'],'passed':bool(checks) and all(checks.values()) and error is None,
                'checks':checks,'actual':actual,'error_type':error,'milliseconds':round((time.perf_counter()-started)*1000,2)})
    return {'benchmark_version':cases['version'],'case_sha256':hashlib.sha256(dataset.read_bytes()).hexdigest(),
        'validation_type':'offline_synthetic_software_scenarios','annotation_status':cases['annotation_status'],
        'live_model_calls':0,'real_learners':0,'passed':all(r['passed'] for r in results),'results':results,
        'summary':{'passed':sum(r['passed'] for r in results),'cases':len(results)}}


def main() -> None:
    parser=argparse.ArgumentParser();parser.add_argument('--output',default='artifacts/planner-benchmarks.json')
    args=parser.parse_args();report=run();path=Path(args.output);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,indent=2,default=str));print(json.dumps(report['summary']))
    if not report['passed']:raise SystemExit(1)


if __name__=='__main__': main()
