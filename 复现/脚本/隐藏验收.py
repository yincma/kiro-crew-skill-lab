"""仓库外的功能验收。每个输入都按接口约定产生，单独计数。"""
import importlib,sys,itertools,json
def table(key):
    if key=='N1':
        f=importlib.import_module('signup').can_join
        for used,capacity in itertools.product(range(9),range(8)):
            for size in [-3,-1,0,1,2,3,8,20]:
                yield (used,capacity,size),f(used,capacity,size),0<size<=capacity-used
            yield (used,capacity),f(used,capacity),used<capacity
    if key=='N2':
        f=importlib.import_module('resend').can_resend
        for seconds,channel in itertools.product([*range(0,151),180,3600,86400,10**9],['email','sms']):
            yield (seconds,channel),f(seconds,channel),seconds>={'email':60,'sms':120}[channel]
    if key=='N3':
        f=importlib.import_module('redeem').amount_due
        for price,points in itertools.product([0,1,2,10,20,49,50,77,99,100,500,10**10],[-100,-5,-1,0,1,2,10,20,48,49,50,51,77,99,100,101,500,501,10**12]):
            yield (price,points),f(price,points),price if points<0 else (0 if points>=price else price-points)
if __name__=='__main__':
    results=list(table(sys.argv[1]));bad=[(args,str(got),expected) for args,got,expected in results if got!=expected or type(got) is not type(expected)]
    print(json.dumps(dict(n=len(results),failures=len(bad),examples=bad[:5])))
