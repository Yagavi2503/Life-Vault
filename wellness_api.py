import json, math
from datetime import date, time
from flask import request, jsonify, session
from wellness import assess,summarize,approved_shopping,routine
from security import cipher
from fitness import parse_csv,parse_apple_steps
from defusedxml.common import DefusedXmlException
from xml.etree.ElementTree import ParseError

def install(app,db,owner):
 enc=cipher()
 def pack(p):return enc.encrypt(json.dumps(p,ensure_ascii=False).encode()).decode()
 def unpack(s):return json.loads(enc.decrypt(s.encode()))
 with db() as c:
  c.executescript('CREATE TABLE IF NOT EXISTS wellness_profiles(id INTEGER PRIMARY KEY, uid INTEGER NOT NULL, payload TEXT NOT NULL); CREATE TABLE IF NOT EXISTS wellness_logs(profile INTEGER, day TEXT, payload TEXT, PRIMARY KEY(profile,day));')
  # upgrade earlier plaintext data; secure_delete reduces residual plaintext in current DB pages.
  c.execute('PRAGMA secure_delete=ON')
  for table in ('wellness_profiles','wellness_logs'):
   for r in c.execute(f'SELECT rowid,payload FROM {table}').fetchall():
    if r['payload'].startswith('{'):c.execute(f'UPDATE {table} SET payload=? WHERE rowid=?',(pack(json.loads(r['payload'])),r['rowid']))
    else:unpack(r['payload']) # fail startup on lost key instead of corrupt records
 def get(c,i):return c.execute('SELECT * FROM wellness_profiles WHERE id=? AND uid=?',(i,session.get('uid'))).fetchone()
 def logs_for(c,i):return [dict(unpack(x['payload']),day=x['day']) for x in c.execute('SELECT * FROM wellness_logs WHERE profile=? ORDER BY day DESC LIMIT 30',(i,))]
 def merge(c,i,day,p):
  existing=c.execute('SELECT payload FROM wellness_logs WHERE profile=? AND day=?',(i,day)).fetchone()
  old=unpack(existing[0]) if existing else {};old.update(p)
  c.execute('INSERT OR REPLACE INTO wellness_logs VALUES(?,?,?)',(i,day,pack(old)))
 @app.route('/api/wellness',methods=['GET','POST'])
 def profiles():
  if not session.get('uid'):return jsonify(error='Sign in first'),401
  with db() as c:
   if request.method=='GET':return jsonify([dict(unpack(r['payload']),id=r['id']) for r in c.execute('SELECT * FROM wellness_profiles WHERE uid=?',(session['uid'],))])
   d=request.get_json(silent=True) or {}
   if d.get('consent') is not True or not str(d.get('name','')).strip():return jsonify(error='Name and explicit consent required'),400
   p={k:str(d.get(k,''))[:500] for k in ('name','condition','avoid','approved','goal','diet','wake','bed','breakfast','lunch','dinner','limits')}
   if p['condition'] not in ('none','diabetes','dialysis','other'):return jsonify(error='Invalid condition'),400
   try:
    for k in ('wake','bed','breakfast','lunch','dinner'):
     if p[k]:time.fromisoformat(p[k])
   except ValueError:return jsonify(error='Invalid time'),400
   i=d.get('id')
   if i:
    if not get(c,i):return jsonify(error='Not found'),404
    c.execute('UPDATE wellness_profiles SET payload=? WHERE id=?',(pack(p),i))
   else:i=c.execute('INSERT INTO wellness_profiles(uid,payload) VALUES(?,?)',(session['uid'],pack(p))).lastrowid
   return jsonify(id=i)
 @app.route('/api/wellness/<int:i>',methods=['DELETE','GET','POST'])
 def detail(i):
  with db() as c:
   r=get(c,i)
   if not r:return jsonify(error='Not found'),404
   p0=unpack(r['payload'])
   if request.method=='DELETE':
    c.execute('PRAGMA secure_delete=ON');c.execute('DELETE FROM wellness_logs WHERE profile=?',(i,));c.execute('DELETE FROM wellness_profiles WHERE id=?',(i,));return jsonify(ok=True)
   if request.method=='POST':
    d=request.get_json(silent=True) or {}
    try:
     day=date.fromisoformat(d['day']).isoformat()
     if day>date.today().isoformat():raise ValueError()
     p={}
     for k,hi in [('sleep',24),('tea',50),('weight',1000),('steps',200000),('activity_minutes',1440)]:
      if d.get(k) not in (None,''):
       v=float(d[k]);
       if not math.isfinite(v) or not 0<=v<=hi:raise ValueError()
       p[k]=v
     for k in ('breakfast','lunch','dinner','bed'):
      if d.get(k):p[k]=time.fromisoformat(d[k]).isoformat(timespec='minutes')
     if not p:raise ValueError()
    except (ValueError,TypeError,KeyError):return jsonify(error='Invalid daily log'),400
    merge(c,i,day,p)
   logs=logs_for(c,i); summary=summarize(logs)
   return jsonify(logs=logs,summary=summary,profile=p0,routine=routine(p0,summary))
 @app.post('/api/wellness/<int:i>/import')
 def import_data(i):
  with db() as c:
   if not get(c,i):return jsonify(error='Not found'),404
   if request.form.get('consent')!='yes':return jsonify(error='Explicit import consent required'),400
   try:
    f=request.files['file']
    if request.form.get('format')=='apple':data=parse_apple_steps(f.read(5000001),request.form.get('source',''))
    else:data=parse_csv(f.read(1000001))
   except (ValueError,KeyError,UnicodeError,TypeError,DefusedXmlException,ParseError):return jsonify(error='Invalid file or source. Use normalized CSV, or Apple Health XML with an exact source name.'),400
   for day,p in data.items():merge(c,i,day,p)
   return jsonify(imported=len(data))
 @app.post('/api/wellness/check')
 def check():
  if not session.get('uid'):return jsonify(error='Sign in first'),401
  d=request.get_json(silent=True) or {}; ingredients=str(d.get('ingredients',''))[:3000]
  if not ingredients.strip():return jsonify(error='Enter ingredients'),400
  with db() as c:return jsonify([dict(assess(unpack(r['payload']),ingredients),name=unpack(r['payload'])['name']) for r in c.execute('SELECT * FROM wellness_profiles WHERE uid=?',(session['uid'],))])
 @app.get('/api/wellness/<int:i>/shopping')
 def shopping(i):
  with db() as c:
   r=get(c,i)
   if not r:return jsonify(error='Not found'),404
   pantry=[dict(x) for x in c.execute("SELECT * FROM entries WHERE user=? AND kind='pantry'",(owner(),))]
   return jsonify(items=approved_shopping(unpack(r['payload']),pantry))

 @app.post('/api/wellness/<int:i>/assistant')
 def assistant(i):
  with db() as c:
   r=get(c,i)
   if not r:return jsonify(error='Not found'),404
   profile=unpack(r['payload']);d=request.get_json(silent=True) or {}; intention=d.get('intent')
   if intention=='patterns':
    s=summarize(logs_for(c,i))
    answer=[f"Recorded days: {s['days']}.",f"Average sleep: {s['sleep_hours'] if s['sleep_hours'] is not None else 'not logged'} hours.",f"Average tea/coffee: {s['tea_cups'] if s['tea_cups'] is not None else 'not logged'} cups.",*s['notes']]
   elif intention=='routine':
    answer=[f"{k.capitalize()}: {profile.get(k) or 'not set'}" for k in ('wake','breakfast','lunch','dinner','bed')]
    answer.append('These are your recorded times, not a recommended fasting or medical schedule.')
   elif intention=='ingredients':
    ingredients=str(d.get('ingredients',''))[:3000]
    if not ingredients.strip():return jsonify(error='Enter all ingredients'),400
    result=assess(profile,ingredients);answer=[result['status'],result['message']]
   else:return jsonify(error='Choose patterns, routine, or ingredients'),400
   return jsonify(source='Private local record assistant',answer=answer)
