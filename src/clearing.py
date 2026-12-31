"""승인별 수수료를 계산하고 미지급금 대사 후 차액만 가맹점으로 보낸다."""


def fee(won):
    """교육용 2% 수수료를 거래별로 원 단위 반올림한다."""
    if type(won)!=int or won<0:
        raise ValueError("정산 금액")
    return (won*2+50)//100


class Batch:
    def __init__(self):
        self.paid={}
        self.runs=0
        self.adjustments=0
        self.gap=0

    def report(self,sales,holding):
        active=[r for r in sales if r["state"]=="결제 완료"]
        due=[r for r in active if r["id"] not in self.paid]
        gross=sum(r["won"] for r in due)
        fees=sum(fee(r["won"]) for r in due)
        return dict(due=len(due),gross=gross,fee=fees,net=gross-fees,
                    difference=holding+self.gap-gross,paid=sum(self.paid.values()),
                    totalFee=sum(fee(r["won"]) for r in active if r["id"] in self.paid),
                    runs=self.runs,adjustments=self.adjustments)

    def settle(self,sales,holding,post):
        """지급 원장에 차이가 남으면 일부만 지급하지 않고 전체 묶음을 보류한다."""
        rows=list(sales)
        report=self.report(rows,holding)
        if report["difference"]:
            return "대사 차이 · 지급 보류"
        if not report["due"]:
            return "추가 지급 없음"
        for row in rows:
            n=row["id"]
            if n in self.paid or row["state"]!="결제 완료":
                continue
            cost=fee(row["won"])
            net=row["won"]-cost
            if cost:
                post("fee"+str(n),"holding","fee",cost)
            if net:
                post("net"+str(n),"holding","merchant",net)
            self.paid[n]=net
        self.runs+=1
        return "지급 완료"

    def release(self,item,balance,post):
        """이미 정산했으면 수수료와 순지급액을 같은 요청에서 회수한다."""
        n=item["id"]
        key=str(n)
        if n in self.paid:
            net=self.paid[n]
            cost=item["won"]-net
            if balance["merchant"]<net or balance["fee"]<cost:
                return False
            if net:
                post("return"+key,"merchant","holding",net)
            if cost:
                post("reverse"+key,"fee","holding",cost)
            del self.paid[n]
            self.adjustments+=1
        if item["won"]:
            post("refund"+key,"holding","wallet",item["won"])
        return True
