import os, logging
from datetime import datetime
logging.basicConfig(level=logging.INFO, format='[Quota] %(message)s')
try:
  import redis
except Exception:
  print("[ERROR] pip install redis"); exit(2)

class Quota:
  LIMITS = {"jules_tasks":300, "gemini_hypotheses":50}
  def __init__(self, host=os.getenv("REDIS_HOST","localhost")):
    self.r = redis.Redis(host=host, port=6379, decode_responses=True)
    try: self.r.ping()
    except Exception as e: print(f"[WARN] Redis down: {e}"); self.r=None
  def check(self, kind):
    if not self.r or kind not in self.LIMITS: return True
    key=f"quota:{kind}:{datetime.utcnow():%Y-%m-%d}"
    pipe=self.r.pipeline(); pipe.incr(key); pipe.expire(key, 90000); used,_=pipe.execute()
    remaining = self.LIMITS[kind] - used
    logging.info(f"{kind}: {used}/{self.LIMITS[kind]} used, {remaining} remaining")
    return used<=self.LIMITS[kind]

if __name__=="__main__":
  import sys; q=Quota(); 
  exit(0 if (len(sys.argv)>1 and q.check(sys.argv[1])) or not q.r else 1)
