from flask import Flask, request, jsonify, send_from_directory, session
import sqlite3, os, secrets, datetime, math, urllib.request, urllib.error, json, time, collections, threading
from contextlib import contextmanager
from security import persistent_key
from scanners import decode,identify
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import generate_password_hash, check_password_hash
app=Flask(__name__,static_folder='static'); app.secret_key=persistent_key('SECRET_KEY',lambda:secrets.token_hex(32))
if os.getenv('TRUST_PROXY')=='1':app.wsgi_app=ProxyFix(app.wsgi_app,x_proto=1,x_host=1)
DB=os.environ.get('DATABASE','freshtrack.db')
@contextmanager
def db():
 c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row
 try:
  with c:yield c
 finally:c.close()
with db() as c:
 c.executescript('CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,password TEXT); CREATE TABLE IF NOT EXISTS entries(id INTEGER PRIMARY KEY,user INTEGER,kind TEXT,name TEXT,category TEXT,qty REAL,unit TEXT,expiry TEXT,cost REAL,status TEXT,day TEXT);')
with db() as c:
 c.execute('CREATE TABLE IF NOT EXISTS households(user INTEGER PRIMARY KEY, owner INTEGER NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS invites(code TEXT PRIMARY KEY, owner INTEGER, expires TEXT)')
 c.execute('CREATE TABLE IF NOT EXISTS budgets(owner INTEGER PRIMARY KEY, amount REAL)')
 if 'created' not in [r[1] for r in c.execute('PRAGMA table_info(entries)')]: c.execute("ALTER TABLE entries ADD COLUMN created TEXT DEFAULT ''")
app.config.update(MAX_CONTENT_LENGTH=6*1024*1024, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=os.getenv('COOKIE_SECURE')=='1')
def owner():
 uid=session.get('uid')
 with db() as c:
  r=c.execute('SELECT owner FROM households WHERE user=?',(uid,)).fetchone()
 return r[0] if r else uid
@app.before_request
def protect():
 if request.is_json and request.method in ('POST','PATCH','DELETE'):
  if not isinstance(request.get_json(silent=True),dict):return jsonify(error='Expected a JSON object'),400
 if request.path.startswith('/api/') and request.method in ('POST','PATCH','DELETE') and request.headers.get('X-FreshTrack')!='1':
  return jsonify(error='Missing request verification header'),403
 if request.method in ('POST','PATCH','DELETE') and request.headers.get('Origin') and request.headers['Origin'] != request.host_url.rstrip('/'):
  return jsonify(error='Cross-origin request rejected'),403
@app.after_request
def headers(response):
 response.headers['X-Content-Type-Options']='nosniff'
 response.headers['X-Frame-Options']='DENY'
 response.headers['Referrer-Policy']='same-origin'
 if request.path.startswith('/api/'):response.headers['Cache-Control']='no-store'
 return response
@app.errorhandler(413)
def large(e):return jsonify(error='Upload too large'),413
@app.errorhandler(400)
def malformed(e):return jsonify(error='Invalid request'),400
@app.errorhandler(415)
def unsupported(e):return jsonify(error='Unsupported request type'),415
_attempts=collections.defaultdict(collections.deque)
_lock=threading.Lock()
def limit(key,n,window):
 now=time.monotonic()
 with _lock:
  # prune stale keys and bound state
  if len(_attempts)>4096:
   for k,q in list(_attempts.items()):
    if not q or q[-1]<now-600:del _attempts[k]
   if len(_attempts)>4096:return False
  q=_attempts[key]
  while q and q[0]<now-window:q.popleft()
  if len(q)>=n:return False
  q.append(now);return True
@app.get('/api/health')
def health():return jsonify(ok=True)
@app.get('/sw.js')
def sw(): return send_from_directory('static','sw.js')
@app.get('/')
def home(): return send_from_directory('static','index.html')
@app.post('/api/auth')
def auth():
 if not limit(('auth',request.remote_addr),20,600):return jsonify(error='Too many attempts; try later'),429
 d=request.get_json(silent=True) or {}
 if not isinstance(d,dict):return jsonify(error='Invalid request'),400
 email=str(d.get('email','')).strip().lower(); pw=d.get('password','')
 if not isinstance(pw,str) or len(pw)>256 or len(email)>254:return jsonify(error='Invalid credentials'),400
 if '@' not in email or len(pw)<8:return jsonify(error='Enter a valid email and at least 8 password characters'),400
 with db() as c:
  if d.get('register'):
   try:c.execute('INSERT INTO users(email,password) VALUES(?,?)',(email,generate_password_hash(pw)))
   except sqlite3.IntegrityError:return jsonify(error='Account already exists'),409
  u=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
  if not u or not check_password_hash(u['password'],pw):return jsonify(error='Invalid credentials'),401
  session.clear();session['uid']=u['id'];return jsonify(ok=True)
@app.post('/api/logout')
def logout():session.clear();return jsonify(ok=True)
@app.route('/api/entries',methods=['GET','POST'])
def entries():
 if not session.get('uid'):return jsonify(error='Sign in first'),401
 with db() as c:
  if request.method=='GET':return jsonify([dict(r) for r in c.execute('SELECT * FROM entries WHERE user=? ORDER BY id DESC',(owner(),))])
  d=request.get_json(silent=True) or {}
  try:
   kind=d['kind'];name=d['name'].strip();qty=float(d.get('qty',1));cost=float(d.get('cost',0))
   if kind not in ('pantry','shopping','meal','reminder') or not name or len(name)>200 or not math.isfinite(qty) or not math.isfinite(cost) or qty<=0 or cost<0:raise ValueError()
   for field in ('expiry','day'):
    if d.get(field):datetime.date.fromisoformat(d[field])
   if any(not isinstance(d.get(k,''),str) or len(d.get(k,''))>100 for k in ('category','unit','expiry','day')):raise ValueError()
   if kind=='reminder' and not d.get('day'):raise ValueError()
   c.execute('INSERT INTO entries(user,kind,name,category,qty,unit,expiry,cost,status,day,created) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(owner(),kind,name,d.get('category','Other'),qty,d.get('unit','pcs'),d.get('expiry',''),cost,'active',d.get('day',''),datetime.date.today().isoformat()))
  except (ValueError,KeyError,TypeError,AttributeError):return jsonify(error='Invalid entry'),400
 return jsonify(ok=True)
@app.route('/api/entries/<int:i>',methods=['PATCH','DELETE'])
def change(i):
 if not session.get('uid'):return jsonify(error='Sign in first'),401
 with db() as c:
  root=owner()
  entry=c.execute('SELECT * FROM entries WHERE id=? AND user=?',(i,root)).fetchone()
  if not entry:return jsonify(error='Not found'),404
  if request.method=='DELETE':c.execute('DELETE FROM entries WHERE id=? AND user=?',(i,root))
  else:
   s=(request.get_json(silent=True) or {}).get('status');
   if s not in (('active','used','wasted') if entry['kind']=='pantry' else ('active','done')):return jsonify(error='Invalid status'),400
   c.execute('UPDATE entries SET status=? WHERE id=? AND user=?',(s,i,owner()))
 return jsonify(ok=True)
from intelligence import insights, ask_ai, receipt_lines
@app.post('/api/intelligence')
def intelligence():
 if not session.get('uid'): return jsonify(error='Sign in first'),401
 with db() as c: rows=[dict(r) for r in c.execute('SELECT * FROM entries WHERE user=? AND kind=?',(owner(),'pantry'))]
 if not limit(('ai',session['uid']),12,600):return jsonify(error='Try again later'),429
 mode=(request.get_json(silent=True) or {}).get('mode','analytics')
 if os.getenv('OPENAI_API_KEY') and (request.get_json(silent=True) or {}).get('consent') is not True:return jsonify(error='Confirm external AI data processing first'),400
 if mode not in ('analytics','recipes'): return jsonify(error='Invalid mode'),400
 summary=insights(rows)
 try: return jsonify(summary=summary, advice=ask_ai(mode,summary), source='AI' if os.getenv('OPENAI_API_KEY') else 'Rules')
 except Exception: return jsonify(summary=summary,advice=summary['tips'],source='Rules (AI unavailable)')
@app.post('/api/receipt')
def receipt():
 if not session.get('uid'): return jsonify(error='Sign in first'),401
 if not limit(('scan',session['uid']),30,600):return jsonify(error='Try again later'),429
 f=request.files.get('image')
 if not f: return jsonify(error='Upload an image'),400
 try: return jsonify(items=receipt_lines(f.read(5000001)))
 except Exception: return jsonify(error='Could not read receipt. Use a clear image and ensure Tesseract is installed.'),422
from intelligence import forecast, shopping_suggestions
@app.route('/api/household',methods=['GET','POST'])
def household():
 uid=session.get('uid')
 if not uid:return jsonify(error='Sign in first'),401
 with db() as c:
  if request.method=='POST':c.execute('BEGIN IMMEDIATE')
  root=owner()
  if request.method=='POST':
   d=request.json or {}; action=d.get('action')
   if action=='invite':
    if root!=uid:return jsonify(error='Only owner can invite'),403
    code=secrets.token_urlsafe(18); c.execute('INSERT INTO invites VALUES(?,?,?)',(code,root,(datetime.datetime.now(datetime.UTC)+datetime.timedelta(days=1)).isoformat()));return jsonify(code=code)
   if action=='join':
    r=c.execute('SELECT * FROM invites WHERE code=? AND expires>?',(d.get('code'),datetime.datetime.now(datetime.UTC).isoformat())).fetchone()
    if not r or root!=uid or r['owner']==uid or c.execute('SELECT 1 FROM households WHERE user=?',(r['owner'],)).fetchone():return jsonify(error='Invalid invite or already joined'),400
    if c.execute('SELECT 1 FROM households WHERE owner=?',(uid,)).fetchone():return jsonify(error='Leave your existing household first'),400
    c.execute('INSERT INTO households VALUES(?,?)',(uid,r['owner']));c.execute('DELETE FROM invites WHERE code=? OR owner=?',(d.get('code'),uid));return jsonify(ok=True)
   if action=='leave':c.execute('DELETE FROM households WHERE user=?',(uid,));return jsonify(ok=True)
   return jsonify(error='Invalid action'),400
  return jsonify(owner=root==uid,members=[r[0] for r in c.execute('SELECT email FROM users WHERE id=? OR id IN (SELECT user FROM households WHERE owner=?)',(root,root))])
@app.route('/api/planning',methods=['GET','POST'])
def planning():
 if not session.get('uid'):return jsonify(error='Sign in first'),401
 root=owner()
 with db() as c:
  if request.method=='POST':
   try:
    amount=float(request.json['budget']);
    if not math.isfinite(amount) or amount<0:raise ValueError()
   except (ValueError,TypeError,KeyError,AssertionError):return jsonify(error='Invalid budget'),400
   c.execute('INSERT OR REPLACE INTO budgets VALUES(?,?)',(root,amount))
  r=c.execute('SELECT amount FROM budgets WHERE owner=?',(root,)).fetchone(); rows=[dict(x) for x in c.execute("SELECT * FROM entries WHERE user=? AND kind='pantry'",(root,))]
 return jsonify(budget=r[0] if r else 0,forecast=forecast(rows),suggestions=shopping_suggestions(rows))
@app.get('/api/product/<code>')
def product(code):
 if not session.get('uid'):return jsonify(error='Sign in first'),401
 if not code.isdigit() or not 8<=len(code)<=14:return jsonify(error='Invalid barcode'),400
 try:
  req=urllib.request.Request('https://world.openfoodfacts.org/api/v2/product/'+code+'.json?fields=product_name,quantity',headers={'User-Agent':'FreshTrack/1.0 (household grocery app)'})
  with urllib.request.urlopen(req,timeout=8) as r: result=json.load(r)
  if not result.get('product',{}).get('product_name'):return jsonify(error='Product not found'),404
  return jsonify(result['product'])
 except urllib.error.HTTPError as e:
  if e.code==404:return jsonify(error='Product not found'),404
  return jsonify(error='Product service unavailable'),503
 except Exception:return jsonify(error='Product service unavailable'),503
@app.post('/api/scan/<mode>')
def scan(mode):
 if not session.get('uid'):return jsonify(error='Sign in first'),401
 if mode not in ('barcode','vision'):return jsonify(error='Unknown scan mode'),404
 if not limit(('scan',session['uid']),30,600):return jsonify(error='Try again later'),429
 f=request.files.get('image')
 if not f:return jsonify(error='Choose an image'),400
 if mode=='vision':
  if request.form.get('consent')!='yes':return jsonify(error='Confirm external image processing'),400
  if not os.getenv('OPENAI_API_KEY'):return jsonify(error='AI vision is not configured'),503
 try:
  raw=f.read(5000001)
  return jsonify(items=decode(raw) if mode=='barcode' else identify(raw))
 except Exception:return jsonify(error='Scan unsuccessful. Check image quality or provider availability.'),422
from wellness_api import install
install(app,db,owner)
from menu_api import install as install_menu
install_menu(app,db,owner)
from notifications import install as install_push
install_push(app,db)
if __name__=='__main__':app.run(port=5000)
