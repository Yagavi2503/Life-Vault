"""Authenticated LifeVault planning endpoints; ordinary household taste preferences only."""
import datetime,json
from flask import request,jsonify,session
from menu_engine import options_for,best_menu,today_dish,RECIPES,normalize

def install(app,db,owner):
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS taste_people(id INTEGER PRIMARY KEY, owner INTEGER NOT NULL, nickname TEXT NOT NULL COLLATE NOCASE, avoid TEXT NOT NULL, UNIQUE(owner,nickname));
        CREATE TABLE IF NOT EXISTS recipe_votes(owner INTEGER NOT NULL, name TEXT NOT NULL, vote INTEGER NOT NULL, PRIMARY KEY(owner,name));
        CREATE TABLE IF NOT EXISTS menu_history(id INTEGER PRIMARY KEY, owner INTEGER NOT NULL, saved TEXT NOT NULL, payload TEXT NOT NULL);
        """)
    def collect(c,root,person,size):
        people=[dict(r) for r in c.execute('SELECT id,nickname,avoid FROM taste_people WHERE owner=? ORDER BY id',(root,))]
        selected=people if not person else [p for p in people if p['id']==person]
        if person and not selected:raise ValueError('Unknown household taste profile')
        rows=[dict(r) for r in c.execute('SELECT * FROM entries WHERE user=?',(root,))]
        votes={r['name']:r['vote'] for r in c.execute('SELECT name,vote FROM recipe_votes WHERE owner=?',(root,))}
        today=datetime.date.today().isoformat()
        options,dated=options_for(rows,selected,votes,today)
        history=[dict(json.loads(r['payload']),saved=r['saved'],id=r['id']) for r in c.execute('SELECT id,saved,payload FROM menu_history WHERE owner=? ORDER BY id DESC LIMIT 10',(root,))]
        due=[r for r in rows if r['kind']=='reminder' and r['status']=='active' and r['day'] and r['day']<=today]
        return dict(people=people,options=options,menu=best_menu(options,dated,size),today=today_dish(options),dated=sorted(dated),history=history,due=due,date=today)
    @app.route('/api/menus',methods=['GET','POST'])
    def menus():
        if not session.get('uid'):return jsonify(error='Sign in first'),401
        try:
            d=request.args if request.method=='GET' else request.get_json(silent=True) or {}
            size=int(d.get('size',3));person=int(d.get('person',0) or 0)
            if not 1<=size<=3 or person<0:raise ValueError('Invalid meal count or person')
        except (ValueError,TypeError):return jsonify(error='Invalid menu inputs'),400
        with db() as c:
            if request.method=='POST':c.execute('BEGIN IMMEDIATE')
            root=owner()
            try:
                if request.method=='GET':return jsonify(collect(c,root,person,size))
                action=d.get('action')
                if action=='person':
                    name=d.get('nickname','');avoid=d.get('avoid','')
                    if not isinstance(name,str) or not isinstance(avoid,str) or not name.strip() or len(name)>80 or len(avoid)>400:raise ValueError('Use a nickname and comma-separated ordinary preferences')
                    if c.execute('SELECT count(*) FROM taste_people WHERE owner=?',(root,)).fetchone()[0]>=50:raise ValueError('Taste profile limit reached')
                    try:c.execute('INSERT INTO taste_people(owner,nickname,avoid) VALUES(?,?,?)',(root,name.strip(),avoid.strip()))
                    except Exception as e:
                        if 'UNIQUE constraint' in str(e):raise ValueError('Nickname already exists')
                        raise
                elif action=='remove_person':
                    c.execute('DELETE FROM taste_people WHERE owner=? AND id=?',(root,person));person=0
                elif action=='vote':
                    name=d.get('name');vote=d.get('vote')
                    if name not in dict(RECIPES) or type(vote) is not int or vote not in (-1,1):raise ValueError('Invalid rating')
                    existing=c.execute('SELECT vote FROM recipe_votes WHERE owner=? AND name=?',(root,name)).fetchone()
                    if existing and existing[0]==vote:c.execute('DELETE FROM recipe_votes WHERE owner=? AND name=?',(root,name))
                    else:c.execute('INSERT OR REPLACE INTO recipe_votes VALUES(?,?,?)',(root,name,vote))
                elif action=='clear_history':
                    c.execute('DELETE FROM menu_history WHERE owner=?',(root,))
                elif action in ('save','shopping','plan','today_shopping'):
                    result=collect(c,root,person,size)
                    menu=result['menu']
                    if action=='today_shopping':
                        dish=result['today']
                        if not dish:raise ValueError('No dish available')
                        menu={'shopping':dish['missing']}
                    if not menu:raise ValueError('No menu available')
                    if action=='save':
                        c.execute('INSERT INTO menu_history(owner,saved,payload) VALUES(?,?,?)',(root,datetime.datetime.now(datetime.UTC).isoformat(),json.dumps(menu)))
                        c.execute('DELETE FROM menu_history WHERE owner=? AND id NOT IN (SELECT id FROM menu_history WHERE owner=? ORDER BY id DESC LIMIT 10)',(root,root))
                    else:
                        kind='meal' if action=='plan' else 'shopping'
                        day=result['date'] if kind=='meal' else ''
                        names=menu['meals'] if kind=='meal' else menu['shopping']
                        existing={normalize(r['name']) for r in c.execute('SELECT name FROM entries WHERE user=? AND kind=? AND day=? AND status=?',(root,kind,day,'active'))}
                        for name in names:
                            if normalize(name) not in existing:
                                c.execute('INSERT INTO entries(user,kind,name,category,qty,unit,expiry,cost,status,day,created) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(root,kind,name,'Other',1,'pcs','',0,'active',day,result['date']))
                                existing.add(normalize(name))
                else:raise ValueError('Unknown menu action')
                return jsonify(collect(c,root,person,size))
            except ValueError as e:return jsonify(error=str(e)),400
