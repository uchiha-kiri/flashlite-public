import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from native_bridge import explain_channel_reply

class ChannelErrors(unittest.TestCase):
 def test_timeout_explains_uncertain_operation_and_keeps_evidence(self):
  reply={'code':'reply_timeout','elapsedMs':15008,'dispatched':True,'request':99}
  result=explain_channel_reply(reply,'daily_step')
  self.assertIn('未重发',result['message']);self.assertIn('15008ms',result['message'])
  self.assertEqual(result['request'],99);self.assertEqual(result['code'],'reply_timeout')
 def test_success_and_game_messages_untouched(self):
  reply={'code':'ok','message':'任务完成'};self.assertEqual(explain_channel_reply(reply.copy(),'daily_step'),reply)
 def test_cancel_is_distinct_from_timeout(self):
  message=explain_channel_reply({'code':'target_status_changed'},'daily_step')['message']
  self.assertNotIn('超时',message);self.assertIn('该账号页面或连接状态',message)

if __name__=='__main__':unittest.main()
