import sys, os, datetime as dt
os.chdir(sys.argv[1]); sys.path.insert(0, '.')
from app.db.session import SessionLocal
from app.services import game
from app.core.seed import seed_for_date
db = SessionLocal(); days = 0; overlap = 0
d0 = dt.date(2026,1,1)
for i in range(365):
    s = seed_for_date(d0 + dt.timedelta(days=i))
    r = game.build_daily(db, seed=s)
    pool, riv = r[4], r[5]
    pid = {j.id for l in pool.values() for j in l}
    rid = {j.id for rv in riv for j in rv.xi}
    days += 1; overlap += bool(pid & rid)
print(sys.argv[1].split('/')[-2], overlap, '/', days)
