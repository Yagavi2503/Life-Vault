import os,tempfile,unittest,io,json,datetime,sqlite3
from unittest.mock import patch,Mock
from PIL import Image,ImageDraw,ImageFont
import zxingcpp
_TEMP=tempfile.TemporaryDirectory()
os.environ['DATABASE']=_TEMP.name+'/test.db'
os.environ['KEY_DIR']=_TEMP.name+'/keys'
os.environ.pop('OPENAI_API_KEY',None)
from app import app,db,_attempts
from notifications import due
HEAD={'X-FreshTrack':'1'}
class Integration(unittest.TestCase):
 def setUp(self):
  _attempts.clear()
  self.a=app.test_client();self.b=app.test_client()
  self.register(self.a,'a')
  self.register(self.b,'b')
 def register(self,c,n):
  self.assertEqual(c.post('/api/auth',json={'email':n+str(id(self))+'@example.com','password':'password123','register':True},headers=HEAD).status_code,200)
 def post(self,c,path,data):
  return c.post('/api/'+path,json=data,headers=HEAD)
 def add(self,c,name='Rice',cost=50,**kw):
  self.assertEqual(self.post(c,'entries',dict(kind='pantry',name=name,cost=cost,**kw)).status_code,200)
  return c.get('/api/entries').json[0]['id']
 def profile(self,c):
  r=self.post(c,'wellness',{'name':'Private test name','condition':'dialysis','avoid':'peanut','approved':'rice, peanut oil, apples','consent':True});self.assertEqual(r.status_code,200);return r.json['id']
 def test_auth_csrf_and_isolation(self):
  self.assertEqual(app.test_client().get('/api/entries').status_code,401)
  self.assertEqual(self.a.post('/api/entries',json={'kind':'pantry','name':'x'}).status_code,403)
  self.assertEqual(self.a.post('/api/entries',json={'kind':'pantry','name':'x'},headers={**HEAD,'Origin':'https://evil.test'}).status_code,403)
  i=self.add(self.a)
  self.assertEqual(self.b.get('/api/entries').json,[])
  self.assertEqual(self.b.delete('/api/entries/'+str(i),headers=HEAD).status_code,404)
  self.assertEqual(self.post(self.a,'entries',{'kind':'pantry','name':'bad','cost':'nan'}).status_code,400)
 def test_household_and_planning(self):
  i=self.add(self.a,'Milk',65)
  code=self.post(self.a,'household',{'action':'invite'}).json['code']
  self.assertEqual(self.post(self.b,'household',{'action':'join','code':code}).status_code,200)
  self.assertEqual(self.b.get('/api/entries').json[0]['name'],'Milk')
  self.assertEqual(self.b.patch('/api/entries/'+str(i),json={'status':'used'},headers=HEAD).status_code,200)
  self.assertEqual(self.post(self.b,'planning',{'budget':1000}).json['budget'],1000)
  r=self.a.get('/api/planning').json
  self.assertEqual(r['forecast']['last_30_days'],65)
  self.assertEqual(r['suggestions'][0]['name'],'Milk')
  self.post(self.b,'household',{'action':'leave'});self.assertEqual(self.b.get('/api/entries').json,[])
 def test_integrated_menu_and_shopping(self):
  today=datetime.date.today().isoformat()
  old=(datetime.date.today()-datetime.timedelta(days=1)).isoformat()
  self.assertEqual(app.test_client().get('/api/menus').status_code,401)
  initial=self.a.get('/api/menus').json
  self.assertEqual(initial['menu']['evaluated'],56)
  self.add(self.a,'Rice',40,expiry=today)
  self.add(self.a,'Lemon',15,expiry=today)
  self.add(self.a,'Onion',10,expiry=old)
  current=self.a.get('/api/menus?size=1').json
  self.assertEqual(current['today']['name'],'Lemon rice')
  self.assertFalse(current['today']['missing'])
  self.assertIn('onion',next(x for x in current['options'] if x['name']=='Tomato rice')['missing'])
  result=self.post(self.a,'menus',{'action':'person','nickname':'Sam','avoid':'milk, onion'}).json
  person=result['people'][0]['id']
  self.assertFalse(any('milk' in r['items'] or 'onion' in r['items'] for r in result['options']))
  self.assertEqual(self.b.get('/api/menus?person='+str(person)).status_code,400)
  self.assertEqual(self.b.get('/api/menus').json['people'],[])
  menu=result['menu']
  self.assertTrue(menu['shopping'])
  for _ in range(2):self.assertEqual(self.post(self.a,'menus',{'action':'shopping'}).status_code,200)
  shopping=[r['name'] for r in self.a.get('/api/entries').json if r['kind']=='shopping']
  self.assertEqual(sorted(shopping),sorted(menu['shopping']))
  for _ in range(2):self.assertEqual(self.post(self.a,'menus',{'action':'plan'}).status_code,200)
  self.assertEqual(len([r for r in self.a.get('/api/entries').json if r['kind']=='meal']),len(menu['meals']))
  self.post(self.a,'menus',{'action':'vote','name':'Lemon rice','vote':1})
  self.assertEqual(next(x for x in self.a.get('/api/menus').json['options'] if x['name']=='Lemon rice')['vote'],1)
  for _ in range(12):self.assertEqual(self.post(self.a,'menus',{'action':'save'}).status_code,200)
  self.assertEqual(len(self.a.get('/api/menus').json['history']),10)
  self.assertFalse(self.b.get('/api/menus').json['history'])
  code=self.post(self.a,'household',{'action':'invite'}).json['code']
  self.assertEqual(self.post(self.b,'household',{'action':'join','code':code}).status_code,200)
  self.assertEqual(self.b.get('/api/menus').json['people'][0]['nickname'],'Sam')
  self.assertEqual(len(self.b.get('/api/menus').json['history']),10)
  self.assertEqual(self.post(self.b,'entries',{'kind':'reminder','name':'Buy rice','day':today}).status_code,200)
  self.assertEqual(self.a.get('/api/menus').json['due'][0]['name'],'Buy rice')
  self.post(self.b,'household',{'action':'leave'})
  self.assertFalse(self.b.get('/api/menus').json['history'])
 def test_invalid_menu_and_reminder_inputs(self):
  self.assertEqual(self.a.get('/api/menus?size=4').status_code,400)
  self.assertEqual(self.post(self.a,'menus',{'action':'vote','name':'Lemon rice','vote':3}).status_code,400)
  self.assertEqual(self.post(self.a,'entries',{'kind':'reminder','name':'No due date'}).status_code,400)
 def test_wellness_privacy_and_import(self):
  i=self.profile(self.a); today=datetime.date.today().isoformat()
  with db() as c:
   raw=c.execute('SELECT payload FROM wellness_profiles WHERE id=?',(i,)).fetchone()[0]
   self.assertNotIn('Private test name',raw)
  self.assertEqual(self.b.get('/api/wellness/'+str(i)).status_code,404)
  self.assertEqual(self.post(self.a,'wellness/check',{'ingredients':'groundnut, rice'}).json[0]['status'],'Avoid / review')
  self.assertEqual(self.post(self.a,'wellness/check',{'ingredients':'rice'}).json[0]['status'],'Clinician review')
  self.assertEqual(self.a.get('/api/wellness/'+str(i)+'/shopping').json['items'],['rice','apples'])
  self.assertEqual(self.post(self.a,'wellness/'+str(i),{'day':today,'tea':3,'sleep':7}).status_code,200)
  result=self.a.post('/api/wellness/'+str(i)+'/import',data={'consent':'yes','file':(io.BytesIO(f'date,steps,activity_minutes\n{today},5000,25\n'.encode()),'fitness.csv')},headers=HEAD)
  self.assertEqual(result.status_code,200)
  row=self.a.get('/api/wellness/'+str(i)).json
  self.assertEqual(row['summary']['tea_cups'],3);self.assertEqual(row['summary']['steps'],5000)
  xml=f'<HealthData><Record type="HKQuantityTypeIdentifierStepCount" sourceName="Watch" startDate="{today} 09:00:00 +0530" value="200"/><Record type="HKQuantityTypeIdentifierStepCount" sourceName="Phone" startDate="{today} 10:00:00 +0530" value="1000"/></HealthData>'
  result=self.a.post('/api/wellness/'+str(i)+'/import',data={'consent':'yes','format':'apple','source':'Watch','file':(io.BytesIO(xml.encode()),'export.xml')},headers=HEAD)
  self.assertEqual(result.status_code,200,result.json)
  self.assertEqual(self.a.get('/api/wellness/'+str(i)).json['summary']['steps'],200)
  result=self.post(self.a,'wellness/'+str(i)+'/assistant',{'intent':'patterns'})
  self.assertEqual(result.json['source'],'Private local record assistant')
  self.assertEqual(self.post(self.b,'wellness/'+str(i)+'/assistant',{'intent':'patterns'}).status_code,404)
  self.assertEqual(self.a.delete('/api/wellness/'+str(i),headers=HEAD).status_code,200)
  self.assertEqual(self.a.get('/api/wellness/'+str(i)).status_code,404)
 def test_real_barcode_and_receipt(self):
  img=zxingcpp.write_barcode_to_image(zxingcpp.create_barcode('5901234123457',zxingcpp.BarcodeFormat.EAN13),scale=4)
  b=io.BytesIO();Image.frombytes("L",(img.shape[1],img.shape[0]),memoryview(img).tobytes()).save(b,'PNG');b.seek(0)
  r=self.a.post('/api/scan/barcode',data={'image':(b,'barcode.png')},headers=HEAD)
  self.assertEqual(r.json['items'],['5901234123457'])
  im=Image.new('RGB',(1000,400),'white');d=ImageDraw.Draw(im);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',40)
  d.multiline_text((30,30),'STORE\nMilk          65.00\nRice          140.00\nTOTAL        205.00',font=font,fill='black',spacing=15)
  b=io.BytesIO();im.save(b,'PNG');b.seek(0)
  r=self.a.post('/api/receipt',data={'image':(b,'receipt.png')},headers=HEAD)
  self.assertEqual(r.status_code,200,r.json);self.assertEqual([x['name'] for x in r.json['items']],['Milk','Rice'])
 def test_ai_mock_and_fallback(self):
  self.add(self.a,'Tomato',15)
  r=self.post(self.a,'intelligence',{'mode':'analytics'});self.assertEqual(r.json['source'],'Rules')
  with patch.dict(os.environ,{'OPENAI_API_KEY':'test'}),patch('urllib.request.urlopen') as m:
   m.return_value.__enter__.return_value=io.BytesIO(b'{"choices":[{"message":{"content":"Review grocery spending."}}]}')
   self.assertEqual(self.post(self.a,'intelligence',{'mode':'analytics'}).status_code,400)
   r=self.post(self.a,'intelligence',{'mode':'analytics','consent':True})
   self.assertEqual(r.json['source'],'AI');self.assertEqual(r.json['advice'],['Review grocery spending.'])
 def test_push_worker(self):
  self.add(self.a,'Milk',65,expiry=datetime.date.today().isoformat())
  sub={'endpoint':'https://fcm.googleapis.com/fcm/send/test'+str(id(self)),'keys':{'p256dh':'x'*87,'auth':'y'*22}}
  with patch.dict(os.environ,{'VAPID_SUBJECT':'mailto:dev@example.com'}):
   self.assertEqual(self.post(self.a,'push',sub).status_code,200)
   self.assertEqual(self.post(self.b,'push',sub).status_code,409)
   send=Mock(return_value=Mock(status_code=201))
   self.assertGreaterEqual(due(db,sender=send)['sent'],1)
   self.assertEqual(due(db,sender=send)['sent'],0)
   self.assertEqual(self.a.delete('/api/push',json=sub,headers=HEAD).status_code,200)
 def test_vision_mock_and_consent(self):
  def image_file():
   b=io.BytesIO();Image.new('RGB',(200,200),'red').save(b,'PNG');b.seek(0);return b
  with patch.dict(os.environ,{'OPENAI_API_KEY':'test'}),patch('urllib.request.urlopen') as m:
   m.return_value.__enter__.return_value=io.BytesIO(json.dumps({'choices':[{'message':{'content':json.dumps({'items':['Tomato']})}}]}).encode())
   self.assertEqual(self.a.post('/api/scan/vision',data={'image':(image_file(),'food.png')},headers=HEAD).status_code,400)
   result=self.a.post('/api/scan/vision',data={'consent':'yes','image':(image_file(),'food.png')},headers=HEAD)
   self.assertEqual(result.json['items'],['Tomato'])
 def test_product_mock(self):
  with patch('urllib.request.urlopen') as m:
   m.return_value.__enter__.return_value=io.BytesIO(b'{"product":{"product_name":"Test Rice","quantity":"1 kg"}}')
   self.assertEqual(self.a.get('/api/product/5901234123457').json['product_name'],'Test Rice')
if __name__=='__main__':unittest.main()
