import sys,tempfile,unittest,threading
from pathlib import Path
from types import SimpleNamespace as S
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from account_run_log import AccountRunLog,safe_name,log_directory

class AccountLogTests(unittest.TestCase):
 def test_stop_last_step_and_single_lines_append(self):
  with tempfile.TemporaryDirectory() as folder:
   log=AccountRunLog(folder,'小号一');log.start('并行',['生存演习'])
   log.progress('生存演习','等待战斗');log.progress('生存演习','等待战斗')
   log.finish('本轮停止','F8\n已停止',S(task='生存演习',step='等待结算'))
   AccountRunLog(folder,'小号一').start('并行',['签到'])
   lines=log.path.read_text('utf8').splitlines()
   self.assertEqual(len(lines),4);self.assertIn('最后阶段：等待结算',lines[2]);self.assertEqual(log.path.name,'小号一.log')
 def test_identical_names_are_separate_and_filenames_safe(self):
  with tempfile.TemporaryDirectory() as folder:
   one=Path(folder)/'profiles'/('a'*32);two=Path(folder)/'profiles'/('b'*32)
   a=AccountRunLog(one,'同名');b=AccountRunLog(two,'同名')
   a.start('并行',['A']);b.start('并行',['B'])
   self.assertNotEqual(a.path,b.path);self.assertEqual(log_directory(one),log_directory(two))
   self.assertNotIn('计划：B',a.path.read_text('utf8'))
   self.assertEqual(safe_name('CON'),'_CON');self.assertNotIn('/',safe_name('../a/b:*?'))
 def test_concurrent_writes_are_complete_lines(self):
  with tempfile.TemporaryDirectory() as folder:
   writers=[AccountRunLog(folder,'账号') for _ in range(4)]
   threads=[threading.Thread(target=lambda w=w:[w.write('任务',str(i)) for i in range(30)]) for w in writers]
   for t in threads:t.start()
   for t in threads:t.join()
   lines=writers[0].path.read_text('utf8').splitlines()
   self.assertEqual(len(lines),120);self.assertTrue(all(line.count(' | ')==3 for line in lines))

if __name__=='__main__':unittest.main()
