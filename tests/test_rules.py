"""ClearingFlow 규칙과 장애 경계를 외부 접속 없이 검증한다."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"src"))
from clearing import *


class TestRules(unittest.TestCase):
    def test_round(self):
        """반올림 경계와 지급 불일치 시 무변경을 확인한다."""
        self.assertEqual([fee(n) for n in (3524,3525)],[70,71])
        b=Batch()
        rows=[dict(id=1,state="결제 완료",won=3500)]
        self.assertIn("보류",b.settle(rows,3600,lambda *args:self.fail()))
        self.assertFalse(b.paid)

    def test_adjustment(self):
        """지급 완료 건은 재실행하지 않고 환불 가능액을 먼저 확인한다."""
        b=Batch()
        rows=[dict(id=1,state="결제 완료",won=3500)]
        log=[]
        def post(*args):log.append(args)
        b.settle(rows,3500,post)
        b.settle(rows,0,post)
        self.assertFalse(b.release(rows[0],dict(merchant=0,fee=70),post))
        self.assertEqual(len(log),2)
        self.assertTrue(b.release(rows[0],dict(merchant=3430,fee=70),post))
        self.assertEqual(log[-1],("refund1","holding","wallet",3500))
        self.assertEqual(b.adjustments,1)
