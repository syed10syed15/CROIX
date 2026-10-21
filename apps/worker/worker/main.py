"""Run explicit maintenance once or periodically. No pretend analytics jobs."""
import argparse,json,sys,time
from pathlib import Path
from datetime import datetime,timezone,timedelta
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'apps'/'api'))
from app.database import SessionLocal
from app.models import RefreshToken,EmailToken,TurnReceipt

def maintain(db,now=None):
 now=now or datetime.now(timezone.utc)
 # Keep replay receipts for 30 days. Evidence/decisions are never age-deleted here.
 counts={}
 for model,condition in [(RefreshToken,RefreshToken.expires_at<now-timedelta(days=30)),(EmailToken,EmailToken.expires_at<now-timedelta(days=7)),(TurnReceipt,TurnReceipt.created_at<now-timedelta(days=30))]:
  counts[model.__tablename__]=db.query(model).filter(condition).delete(synchronize_session=False)
 db.commit();return counts

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--once',action='store_true');ap.add_argument('--interval',type=int,default=3600);a=ap.parse_args()
 while True:
  with SessionLocal() as db:print(json.dumps({'maintenance':maintain(db)}),flush=True)
  if a.once:return
  time.sleep(max(60,a.interval))
if __name__=='__main__':main()
