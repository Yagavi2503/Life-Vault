"""Web push subscriptions and daily expiry reminders. Run worker separately."""
import os,json,base64,datetime
from urllib.parse import urlsplit
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from pywebpush import webpush,WebPushException
from py_vapid import Vapid
import requests
from security import persistent_key
from flask import request,jsonify,session

def b64(raw):return base64.urlsafe_b64encode(raw).decode().rstrip('=')
def private_key():return persistent_key('VAPID_PRIVATE_KEY',lambda:b64(ec.generate_private_key(ec.SECP256R1()).private_numbers().private_value.to_bytes(32,'big')))
def public_key():
 key=ec.derive_private_key(int.from_bytes(base64.urlsafe_b64decode(private_key()+'='),'big'),ec.SECP256R1())
 return b64(key.public_key().public_bytes(Encoding.X962,PublicFormat.UncompressedPoint))
def valid(sub):
 try:
  u=urlsplit(sub['endpoint'])
  return u.scheme=='https' and not u.username and not u.password and u.port in (None,443) and u.hostname in ('fcm.googleapis.com','updates.push.services.mozilla.com','web.push.apple.com') and len(sub['endpoint'])<2000 and all(isinstance(sub['keys'][k],str) and 10<=len(sub['keys'][k])<=200 for k in ('p256dh','auth'))
 except (KeyError,ValueError,TypeError,AttributeError):return False
class NoRedirect(requests.Session):
 def request(self,*args,**kwargs):
  kwargs['allow_redirects']=False
  return super().request(*args,**kwargs)
def install(app,db):
 with db() as c:
  c.execute('CREATE TABLE IF NOT EXISTS push_subscriptions(endpoint TEXT PRIMARY KEY, uid INTEGER NOT NULL, payload TEXT NOT NULL, last_sent TEXT DEFAULT "")')
 @app.get('/api/push/key')
 def key():
  if not session.get('uid'):return jsonify(error='Sign in first'),401
  return jsonify(public_key=public_key(),configured=bool(os.getenv('VAPID_SUBJECT')))
 @app.route('/api/push',methods=['POST','DELETE'])
 def subscriptions():
  uid=session.get('uid')
  if not uid:return jsonify(error='Sign in first'),401
  sub=request.get_json(silent=True) or {}
  with db() as c:
   if request.method=='DELETE':
    c.execute('DELETE FROM push_subscriptions WHERE uid=? AND endpoint=?',(uid,sub.get('endpoint')));return jsonify(ok=True)
   if not os.getenv('VAPID_SUBJECT'):return jsonify(error='Set VAPID_SUBJECT on server first'),503
   if not valid(sub):return jsonify(error='Unsupported subscription'),400
   existing=c.execute('SELECT uid FROM push_subscriptions WHERE endpoint=?',(sub['endpoint'],)).fetchone()
   if existing and existing[0]!=uid:return jsonify(error='Subscription belongs to another account; unsubscribe on the original account'),409
   if not existing and c.execute('SELECT count(*) FROM push_subscriptions WHERE uid=?',(uid,)).fetchone()[0]>=10:return jsonify(error='Subscription limit reached'),400
   c.execute('INSERT INTO push_subscriptions(endpoint,uid,payload) VALUES(?,?,?) ON CONFLICT(endpoint) DO UPDATE SET payload=excluded.payload',(sub['endpoint'],uid,json.dumps(sub)))
   return jsonify(ok=True)
def due(db,today=None,sender=webpush):
 subject=os.getenv('VAPID_SUBJECT')
 if not subject:return {'sent':0,'skipped':'VAPID_SUBJECT not configured'}
 today=today or datetime.date.today(); until=(today+datetime.timedelta(days=3)).isoformat(); day=today.isoformat()
 with db() as c:subs=[dict(r) for r in c.execute('SELECT * FROM push_subscriptions WHERE last_sent!=?',(day,))]
 sent=failed=0
 for sub in subs:
  with db() as c:
   root=c.execute('SELECT owner FROM households WHERE user=?',(sub['uid'],)).fetchone()
   count=c.execute("SELECT count(*) FROM entries WHERE user=? AND kind='pantry' AND status='active' AND expiry!='' AND expiry<=?",(root[0] if root else sub['uid'],until)).fetchone()[0]
  if not count:continue
  try:
   data=json.loads(sub['payload'])
   if not valid(data):continue
   resp=sender(subscription_info=data,data=json.dumps({'title':'LifeVault reminder','body':'Open LifeVault to review your pantry expiry alerts.'}),vapid_private_key=Vapid.from_string(private_key()),vapid_claims={'sub':subject},ttl=3600,timeout=10,requests_session=NoRedirect())
   if getattr(resp,'status_code',200) not in (200,201,202,204):raise RuntimeError('Push rejected')
   with db() as c:c.execute('UPDATE push_subscriptions SET last_sent=? WHERE endpoint=?',(day,sub['endpoint']))
   sent+=1
  except WebPushException as e:
   if e.response is not None and e.response.status_code in (404,410):
    with db() as c:c.execute('DELETE FROM push_subscriptions WHERE endpoint=?',(sub['endpoint'],))
   failed+=1
  except Exception:failed+=1
 return {'sent':sent,'failed':failed}
