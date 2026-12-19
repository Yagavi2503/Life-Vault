"""Local, conservative wellness support. No medical diets or fasting prescriptions."""
from datetime import date,datetime
import re,math
ALIASES={'peanut':('peanut','groundnut','arachis'), 'milk':('milk','dairy','whey','casein','curd','yogurt','yoghurt','paneer','cheese','butter','ghee'), 'egg':('egg','eggs','albumen'), 'wheat':('wheat','atta','maida','semolina','sooji'), 'soy':('soy','soya','tofu')}
def words(s): return set(re.findall(r'[\w]+',s.casefold()))
def restricted(profile,ingredients):
    hay=ingredients.casefold(); tokens=words(hay); hits=[]
    for restriction in profile.get('avoid','').split(','):
        r=restriction.strip().casefold()
        if r and (r in hay or any(a in tokens for a in ALIASES.get(r,()))): hits.append(r)
    return sorted(set(hits))
def assess(profile,ingredients):
    hits=restricted(profile,ingredients)
    if hits:return {'status':'Avoid / review','message':'Recorded restriction matches: '+', '.join(hits)+'. Confirm labels and cross-contact; this list is not exhaustive.'}
    if profile.get('condition','none')!='none':return {'status':'Clinician review','message':'No clinical clearance inferred. Check the individual prescribed plan, quantities and preparation.'}
    return {'status':'No recorded match','message':'Not a safety guarantee; check labels, allergies and preparation.'}
def summarize(logs):
    def avg(k):
        vals=[x[k] for x in logs if isinstance(x.get(k),(int,float))]
        return round(sum(vals)/len(vals),2) if vals else None
    return {'days':len(logs),'sleep_hours':avg('sleep'),'tea_cups':avg('tea'),'steps':avg('steps'),'activity_minutes':avg('activity_minutes'),'notes':['Maintain consistent meal and sleep routines when possible.','Review logged caffeine timing and added sugar; patterns alone do not establish causation.','For medical restrictions or weight-related goals, use an individualized plan from a qualified clinician.']}
def approved_shopping(profile, pantry):
    # Only suggest explicitly recorded approved items, never infer suitability.
    active={x['name'].casefold().strip() for x in pantry if x['status']=='active'}
    return [x.strip() for x in profile.get('approved','').split(',') if x.strip() and x.strip().casefold() not in active and not restricted(profile,x)]
def routine(profile, summary):
    return {'wake':profile.get('wake',''),'bed':profile.get('bed',''),'breakfast':profile.get('breakfast',''),'lunch':profile.get('lunch',''),'dinner':profile.get('dinner',''),'notes':summary['notes']}
