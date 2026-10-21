"""Upgrade a real prior-version SQLite file and preserve its unverified evidence."""
import os,subprocess,sys
from pathlib import Path
import pytest
from sqlalchemy import create_engine,text,inspect
ROOT=Path(__file__).resolve().parents[2]
def migration(path,revision):
 env={**os.environ,'DATABASE_URL':'sqlite:///'+str(path),'APP_ENV':'test'}
 return subprocess.run([sys.executable,'-m','alembic','upgrade',revision],cwd=ROOT/'apps'/'api',env=env,text=True,capture_output=True,timeout=30)

def test_upgrade_preserves_legacy_data_without_trusting_scores(tmp_path):
 path=tmp_path/'upgrade.db';r=migration(path,'9f1a2b3c4d5e');assert r.returncode==0,r.stderr
 e=create_engine('sqlite:///'+str(path))
 with e.begin() as c:
  c.execute(text("INSERT INTO users(id,email,password_hash,is_verified,is_admin,training_opt_in) VALUES(1,'legacy@example.com','x',1,0,0)"))
  c.execute(text("INSERT INTO mastery(user_id,concept_slug,mastery,confidence,evidence_count,positive_evidence_count,negative_evidence_count,hint_dependency) VALUES(1,'factoring',.91,.8,10,9,1,0)"))
  c.execute(text("INSERT INTO evidence(user_id,concept_slug,signal,strength,confidence,source) VALUES(1,'factoring','positive',1,1,'legacy')"))
 r=migration(path,'head');assert r.returncode==0,r.stderr
 with e.connect() as c:
  assert c.execute(text('select accepted from evidence')).scalar()==0
  assert c.execute(text('select mastery from mastery')).scalar()==.91
  assert c.execute(text('select version_num from alembic_version')).scalar()=='f44release01'
  assert c.execute(text('PRAGMA foreign_key_check')).fetchall()==[]
 from app.database import Base
 assert set(Base.metadata.tables)==set(inspect(e).get_table_names())-{'alembic_version'}
 from sqlalchemy.orm import Session
 from app.learner.evidence_engine import learner_states
 with Session(e) as db:assert learner_states(db,1)['factoring']['mastery'] is None
 e.dispose()

def test_empty_database_migrates_to_head(tmp_path):
 result=migration(tmp_path/'fresh.db','head');assert result.returncode==0,result.stderr
