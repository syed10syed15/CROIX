#!/usr/bin/env python3
"""Back up SQLite before upgrading; stamp recognized unversioned databases only after schema checks."""
import argparse,os,sqlite3,subprocess,sys,tempfile
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def schema(path):
 with sqlite3.connect(path) as c:
  tables=[r[0] for r in c.execute("select name from sqlite_master where type='table'") if not r[0].startswith('sqlite_') and r[0]!='alembic_version']
  return {t:{r[1] for r in c.execute('PRAGMA table_info("'+t.replace('"','""')+'")')} for t in tables}
def alembic(path,*args):
 env={**os.environ,'DATABASE_URL':'sqlite:///'+path.as_posix()}
 subprocess.run([sys.executable,'-m','alembic',*args],cwd=ROOT/'apps/api',env=env,check=True,timeout=60)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--db',required=True);group=ap.add_mutually_exclusive_group();group.add_argument('--from-unversioned-v31',action='store_true');group.add_argument('--from-unversioned-v32',action='store_true');group.add_argument('--from-unversioned-v43',action='store_true');a=ap.parse_args();db=Path(a.db).resolve()
 if not db.is_file():raise SystemExit('Database does not exist. For a new DB run alembic upgrade head.')
 if a.from_unversioned_v31 or a.from_unversioned_v32 or a.from_unversioned_v43:
  with tempfile.TemporaryDirectory() as tmp:
   old=Path(tmp)/'expected.db';alembic(old,'upgrade','e40advanced01' if a.from_unversioned_v43 else 'b32evidence01' if a.from_unversioned_v32 else '9f1a2b3c4d5e')
   expected,actual=schema(old),schema(db)
   if a.from_unversioned_v43 and 'universal_topics' in actual:
    # Only accept the known auto-create v4.3 addition, not arbitrary differences.
    latest=Path(tmp)/'latest.db';alembic(latest,'upgrade','head');expected['universal_topics']=schema(latest)['universal_topics']
   if expected!=actual:raise SystemExit('Schema does not match the selected original version; no changes made. Review its migration history manually.')
 backup=db.with_name(db.name+'.backup-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
 with sqlite3.connect(db) as source,sqlite3.connect(backup) as target:source.backup(target)
 print('Backup:',backup)
 if a.from_unversioned_v31 or a.from_unversioned_v32 or a.from_unversioned_v43:alembic(db,'stamp','e40advanced01' if a.from_unversioned_v43 else 'b32evidence01' if a.from_unversioned_v32 else '9f1a2b3c4d5e')
 alembic(db,'upgrade','head')
 with sqlite3.connect(db) as c:
  if c.execute('PRAGMA foreign_key_check').fetchall():raise SystemExit('Foreign-key check failed; retain the backup and investigate')
 print('Upgrade complete. Existing accepted evidence is preserved; v3.1 heuristic observations remain unverified.')
if __name__=='__main__':main()
