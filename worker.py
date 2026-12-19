import time,sys
from app import db
from notifications import due
while True:
 print(due(db),flush=True)
 if '--once' in sys.argv:break
 time.sleep(600)
