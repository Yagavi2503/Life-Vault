"""LifeVault's exact combination optimizer, ported to Python for shared state."""
from itertools import combinations
from datetime import date

RECIPES = [
    ('Tomato rice', ('rice','tomato','onion')),
    ('Spinach dal', ('lentils','spinach','onion')),
    ('Vegetable upma', ('semolina','carrot','peas')),
    ('Lemon rice', ('rice','lemon')),
    ('Carrot soup', ('carrot','onion','ginger')),
    ('Peas pulao', ('rice','peas','onion')),
    ('Oat bowl', ('oats','banana','milk')),
    ('Chickpea salad', ('chickpeas','cucumber','tomato')),
]
ALIASES={'tomatoes':'tomato','onions':'onion','carrots':'carrot','lemons':'lemon','bananas':'banana','cucumbers':'cucumber','lentil':'lentils','chickpea':'chickpeas','pea':'peas'}
def normalize(value):
    token=value.strip().casefold()
    return ALIASES.get(token,token)

def options_for(rows, people, votes, today):
    avoid={normalize(item) for person in people for item in person['avoid'].split(',') if item.strip()}
    active=set()
    dated=set()
    for row in rows:
        if row['kind']!='pantry' or row['status']!='active':continue
        expiry=row.get('expiry','')
        # Unentered dates are available but require user verification.
        if expiry:
            try: date.fromisoformat(expiry)
            except ValueError:continue
            if expiry<today:continue
        name=normalize(row['name'])
        active.add(name)
        if expiry==today:dated.add(name)
    def preference(item):
        rated=[name for name,items in RECIPES if item in items and name in votes]
        return (1+sum(votes[name]>0 for name in rated))/(2+len(rated))
    result=[]
    for name,items in RECIPES:
        if avoid.intersection(items):continue
        missing=[i for i in items if i not in active]
        urgent=bool(dated.intersection(items))
        taste=sum(preference(i) for i in items)/len(items)
        score=3*(1-len(missing)/len(items))+int(urgent)+taste+votes.get(name,0)
        result.append(dict(name=name,items=list(items),missing=missing,urgent=urgent,score=round(score,8),vote=votes.get(name,0)))
    return sorted(result,key=lambda r:-r['score']),dated

def best_menu(options,dated,size):
    if type(size) is not int or not 1<=size<=3:raise ValueError('Choose 1–3 dishes')
    if not options:return None
    count=min(size,len(options))
    best=None
    key=None
    evaluated=0
    for group in combinations(options,count):
        evaluated+=1
        use=sorted(dated.intersection(i for r in group for i in r['items']))
        shopping=sorted({i for r in group for i in r['missing']})
        score=sum(r['score'] for r in group)
        rank=(len(use),-len(shopping),score)
        if key is None or rank>key:
            key=rank;best=dict(meals=[r['name'] for r in group],useFirst=use,shopping=shopping,score=score)
    return dict(best,evaluated=evaluated)

def today_dish(options):
    return min(options,key=lambda r:(bool(r['missing']),not r['urgent'],len(r['missing']),-r['score']),default=None)
