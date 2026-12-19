"""Imports normalized daily activity CSV, including spreadsheet exports. No OAuth."""
import csv,io,math
from datetime import date
FIELDS={'steps':(0,200000),'activity_minutes':(0,1440),'sleep':(0,24)}
def parse_csv(raw):
    if len(raw)>1_000_000:raise ValueError('File too large')
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    if not reader.fieldnames or 'date' not in reader.fieldnames or not set(FIELDS)&set(reader.fieldnames):raise ValueError('Require date and at least one of steps, activity_minutes, sleep')
    result={}
    for row in reader:
        if len(result)>=366:raise ValueError('Import at most 366 days')
        day=date.fromisoformat(row['date']).isoformat()
        if day>date.today().isoformat():raise ValueError('Future date')
        values={}
        for k,(lo,hi) in FIELDS.items():
            if row.get(k) not in (None,''):
                v=float(row[k]);
                if not math.isfinite(v) or not lo<=v<=hi:raise ValueError('Invalid '+k)
                values[k]=v
        if not values:raise ValueError('No activity values')
        result[day]=values
    if not result:raise ValueError('Empty CSV')
    return result

def parse_apple_steps(raw,source):
    """Read unzipped Apple Health export.xml, only explicit single-source steps."""
    from defusedxml.ElementTree import iterparse
    from datetime import datetime
    from collections import defaultdict
    if not source.strip():raise ValueError('Enter one exact Apple Health source name')
    if len(raw)>5_000_000:raise ValueError('XML file too large')
    results=defaultdict(float)
    for _,e in iterparse(io.BytesIO(raw),events=('end',)):
        if e.tag=='Record' and e.get('type')=='HKQuantityTypeIdentifierStepCount' and e.get('sourceName')==source.strip():
            day=datetime.strptime(e.get('startDate',''),'%Y-%m-%d %H:%M:%S %z').date().isoformat()
            val=float(e.get('value',''))
            if not math.isfinite(val) or val<0 or day>date.today().isoformat():raise ValueError('Invalid data')
            results[day]+=val
            if results[day]>200000 or len(results)>366:raise ValueError('Invalid or excessive daily data')
        e.clear()
    if not results:raise ValueError('No step records for that source')
    return {day:{'steps':steps} for day,steps in results.items()}
