import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch,Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"/"automation"))
from shop_orders import process_shop, put, rules, selected
from workflows import gates,run_skill_books,stamina_tail
from engine import PendingTask

class ShopTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.profile=Path(tmp.name)/"a"
        self.r=SimpleNamespace(check=lambda:None,wait=lambda _:None,report_step=lambda _:None,log=lambda _:None)
        self.row=dict(id=8,item=16,left=6,price=10,name="商品")
        self.put_rule()

    def put_rule(self,quantity=0):
        put(self.profile,"shop-orders",1,{"items":{"8":{"quantity":quantity,"enabled":True,"item":16}}})

    def trade(self,journal,reply):
        with patch("shop_orders.open_shop"),patch("shop_orders.send",side_effect=reply),patch("shop_orders.pages",side_effect=lambda *args:[self.row.copy()]):
            process_shop(self.r,None,1,self.profile,journal,lambda:None)

    def test_defaults_profiles_and_reused_slot(self):
        self.assertFalse(rules(self.profile.parent/"b",1))
        self.assertFalse(selected(1,dict(self.row,item=17),rules(self.profile,1)))
        self.assertTrue(selected(6,dict(self.row,copper=True),{}))
        self.assertFalse(selected(7,dict(self.row,copper=True),{}))
        self.assertTrue(selected(7,dict(self.row,locked=True),{"items":{"8":{"enabled":False}}}))

    def test_quantity_receipt_and_reentry(self):
        for cap,expected in [(0,6),(2,2),(10,6)]:
            with self.subTest(cap=cap):
                self.row["left"]=6
                self.put_rule(cap)
                journal={};issued=[]
                def request(bridge,check,op,*args):
                    if op==2:
                        issued.append(args[2]);self.row["left"]-=args[2]
                        return {"code":"submitted","quantity":args[2]}
                    return {"code":"ok"}
                self.trade(journal,request)
                self.trade(journal,request)
                self.assertEqual(issued,[expected])

    def test_uncertain_purchase_is_only_reconciled(self):
        journal={}
        def request(bridge,check,op,*args):
            if op==2:raise ConnectionError("transport")
            return {"code":"ok"}
        with self.assertRaises(ConnectionError):self.trade(journal,request)
        with self.assertRaisesRegex(ValueError,"未确认"):self.trade(journal,request)
        self.row["left"]=0
        self.trade(journal,request)
        self.assertEqual(journal,{"1/8":{"done":True}})

    def test_illusion_prevents_other_stamina_spending(self):
        self.r.config={"_stamina_tasks":["infinite_illusion","skill_books"]}
        with patch("workflows.stamina_task",return_value=PendingTask("幻象次数未确认")) as prior,patch("workflows.run_native_daily",return_value="已入浴") as native:
            self.assertIsInstance(run_skill_books(self.r),PendingTask)
            self.assertEqual(stamina_tail(self.r),"已入浴")
            self.assertEqual([c.args[1] for c in native.call_args_list],["spring"])
            self.assertEqual([c.args[1] for c in prior.call_args_list],["infinite_illusion"]*2)

    def test_legacy_gates_opt_out_does_not_block_start(self):
        runner=SimpleNamespace(config={"allow_gates":False})
        with patch("workflows.run_native_gates") as start:
            gates(runner)
            start.assert_called_once_with(runner)

