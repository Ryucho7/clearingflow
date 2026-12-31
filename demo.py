"""외부 계정이나 인프라 없이 실행하는 ClearingFlow 합성 예제다."""
import pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).parent/"src"))
from clearing import *

b=Batch()
print(b.report([dict(id=1,won=3500,state="결제 완료")],3500))
