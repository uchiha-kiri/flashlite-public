import sys,unittest
from pathlib import Path
from datetime import datetime
from types import SimpleNamespace as S
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from monitor_status import monitor_rows,snapshot
from market_potions import BEIJING
class MonitorTests(unittest.TestCase):
 def setUp(self):
  self.now=datetime(2026,11,4,18,0,tzinfo=BEIJING)
  self.rows=[dict(id='war',task='guild_war',label='忍界大战',days=[2,5],start='19:30',end='19:40',interval=1,enabled=True,available=True),dict(id='beast',task='guild_beast',label='通灵兽抓捕',days=[2],start='18:00',end='22:00',interval=5,enabled=True,available=True)]
 def test_today_future_and_current(self):
  result=monitor_rows(self.rows,[],True,self.now)
  self.assertEqual([r['label'] for r in result],['通灵兽抓捕','忍界大战'])
  self.assertEqual([r['state'] for r in result],['监视中','等待到点'])
 def test_hide_other_days_disabled_unsupported_expired(self):
  self.assertEqual(monitor_rows(self.rows,[],True,self.now.replace(day=5)),[])
  self.rows[0]['enabled']=False;self.rows[1]['available']=False
  self.assertEqual(monitor_rows(self.rows,[],True,self.now),[])
 def test_running_over_deadline_remains_visible(self):
  records=[dict(row_id='war',at=self.now.isoformat(),status='running')]
  result=monitor_rows(self.rows,records,True,self.now.replace(hour=23))
  self.assertEqual(len(result),1);self.assertEqual(result[0]['state'],'执行中')
 def test_finished_once_hidden_repeat_still_monitored(self):
  records=[dict(row_id='war',at=self.now.isoformat(),status='finished')]
  self.rows[0]['interval']=0
  self.assertEqual(len(monitor_rows(self.rows,records,True,self.now)),1)
  records[0]['status']='cancelled'
  self.assertEqual(len(monitor_rows(self.rows,records,True,self.now)),1)
  self.rows[0]['interval']=1
  self.assertEqual(len(monitor_rows(self.rows,records,True,self.now)),2)
 def test_pause_and_queue_visible(self):
  records=[dict(row_id='beast',at=self.now.isoformat(),status='queued')]
  self.assertEqual(monitor_rows(self.rows,records,True,self.now)[0]['state'],'已到点，等待执行')
  self.assertTrue(all(r['state']=='已暂停' for r in monitor_rows(self.rows,records,False,self.now)))
 def test_black_market_reports_actual_enable(self):
  row=dict(self.rows[0],task='black_market');flag=S(get=lambda:True)
  app=S(timetable=S(managed=True,enabled=flag,plan=S(rows=[row],records=[])))
  self.assertEqual(snapshot(app,self.now)[0],2)
  flag.get=lambda:False;self.assertEqual(snapshot(app,self.now)[0],3)
  row['enabled']=False;self.assertEqual(snapshot(app,self.now)[0],1)
 def test_old_day_receipt_does_not_hide_todays_once_task(self):
  self.rows[0]['interval']=0
  records=[dict(row_id='war',at=self.now.replace(day=3).isoformat(),status='finished')]
  self.assertEqual(len(monitor_rows(self.rows,records,True,self.now)),2)
