"""Calendar/allowlist tests: no live UI, game input or actual scheduling."""
import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"/"automation"))
from market_potions import (BEIJING,MarketPlan,day_slots,next_slot,planned_record,
                            is_target_product,PURCHASE_IMPLEMENTED)

def at(hour,minute=0,second=0,day=28):
    return datetime(2026,10,day,hour,minute,second,tzinfo=BEIJING)

class MarketPlanTests(unittest.TestCase):
    def test_refresh_boundary_does_not_run_early_and_legacy_receipt_dedupes(self):
        plan=MarketPlan(at(11,59,59))
        self.assertEqual(plan.poll(at(12),True),[])
        plan.poll(at(12,4,59),True)
        self.assertEqual(len(plan.poll(at(12,5),True)),1)
        old='2026-10-28/traveling/12:00'
        self.assertEqual(MarketPlan(at(12,4,59),[old]).poll(at(12,5),True),[])
    def test_eight_times_and_correct_merchants(self):
        slots=day_slots(at(0))
        self.assertTrue(all(s.at.minute==5 and s.refresh_at.minute==0 for s in slots))
        self.assertEqual([(s.at.hour,s.merchant) for s in slots],
                         [(8,"black_market"),(11,"black_market"),(12,"traveling"),
                          (14,"black_market"),(17,"black_market"),(18,"traveling"),
                          (20,"black_market"),(23,"black_market")])

    def test_calendar_uses_beijing_even_if_host_utc(self):
        utc=datetime(2026,10,28,4,4,58,tzinfo=timezone.utc)
        plan=MarketPlan(utc)
        due=plan.poll(utc+timedelta(seconds=3),True)
        self.assertEqual(len(due),1)
        self.assertEqual(due[0].merchant,"traveling")
        self.assertEqual(due[0].at.hour,12)
        with self.assertRaises(ValueError):day_slots(datetime(2026,10,28))

    def test_once_and_persisted_duplicate_guard(self):
        plan=MarketPlan(at(11,4,59))
        self.assertEqual(len(plan.poll(at(11,5,1),True)),1)
        self.assertEqual(plan.poll(at(11,5,2),True),[])
        restarted=MarketPlan(at(11,4,59),plan.handled)
        self.assertEqual(restarted.poll(at(11,5,1),True),[])

    def test_disabled_sleep_and_late_start_do_not_catch_up(self):
        plan=MarketPlan(at(8,4,59))
        self.assertEqual(plan.poll(at(8,5,1),False),[])
        self.assertEqual(plan.poll(at(8,5,2),True),[])
        self.assertEqual(plan.poll(at(12,5,1),True),[])
        late=MarketPlan(at(14,5,2))
        self.assertEqual(late.poll(at(14,5,3),True),[])

    def test_rollover_and_next_day(self):
        following=next_slot(at(23,5))
        self.assertEqual((following.at.day,following.at.hour),(29,8))
        self.assertEqual(next_slot(at(11,5)).at.hour,12)
        plan=MarketPlan(at(8,4,59,day=29))
        self.assertEqual(len(plan.poll(at(8,5,1,day=29),True)),1)

    def test_account_states_are_independent(self):
        first,second=MarketPlan(at(11,4,59)),MarketPlan(at(11,4,59))
        first.poll(at(11,5),True)
        self.assertEqual(len(second.poll(at(11,5),True)),1)

    def test_allowlist_is_exact_and_skips_other_sizes(self):
        for value in ("体力药水","体力药水(小)","体力药水（大）"," 体力药水 ( 小 ) "):
            self.assertTrue(is_target_product(value))
        for value in ("体力药水(中)","查克拉药水(大)","体力药水(大)礼包","药水",""):
            self.assertFalse(is_target_product(value))

    def test_schedule_record_never_reports_purchase_before_ack(self):
        record=planned_record(day_slots(at(8))[0],at(8,5,1))
        self.assertTrue(PURCHASE_IMPLEMENTED)
        self.assertFalse(record["purchased"])
        self.assertEqual(record["status"],"pending")

if __name__=="__main__":unittest.main(verbosity=2)
