"""Custom simulation: same demand distribution and inventory rules as the report."""
from itertools import product
from datetime import date, timedelta
import numpy as np

BASE = [('sQ',60,150),('sS',60,200),('TS',7,250)]
OPT = [('sQ',120,150),('sS',120,250),('TS',3,200)]
GRID = [('sQ',s,q) for s,q in product([60,80,100,120,140],[100,150,200])] + [('sS',s,S) for s,S in product([60,80,100,120,140],[180,200,250])] + [('TS',t,S) for t,S in product([3,5,7],[180,200,250,300])]
NAMES = {'sQ':'(s, Q)','sS':'(s, S)','TS':'(T, S)'}

def demand(runs=1000,seed=42,lam0=20,weekend=1.3,promo=3):
    """Same NumPy calls and random-number ordering as the original report."""
    if not 2<=runs<=1000 or not 0<=seed<2**32 or not 0<=lam0<=80 or not 0<=weekend<=3 or not 0<=promo<=5:
        raise ValueError('Tham số nhu cầu không hợp lệ.')
    days=[date(2027,1,1)+timedelta(days=t) for t in range(365)]
    rate=np.array([lam0*(promo if (d.month,d.day) in [(11,11),(12,12)] else weekend if d.weekday()>=5 else 1) for d in days])
    rng=np.random.default_rng(seed)
    orders=rng.poisson(rate,size=(runs,365))
    indices=np.repeat(np.arange(runs*365),orders.ravel())
    quantities=rng.choice([1,2,3],size=indices.size,p=[.7,.2,.1])
    return np.bincount(indices,weights=quantities,minlength=runs*365).astype(int).reshape(runs,365)

def simulate(D,policy,a,b,lead=3,initial=100,hold=500,order=100000,short=100000,trace=False):
    if policy not in NAMES or lead<1 or initial<0 or min(hold,order,short)<0 or a<0 or b<=0 or (policy=='sS' and b<=a) or (policy=='TS' and a<1):
        raise ValueError('Tham số tồn kho không hợp lệ (S>s, T≥1, L≥1).')
    if D.ndim!=2 or not D.size or (D<0).any():raise ValueError('Ma trận nhu cầu không hợp lệ.')
    m,h=D.shape
    inv=np.full(m,initial,dtype=np.int64); pending=np.zeros(m,dtype=np.int64)
    arrivals=np.zeros((h+lead,m),dtype=np.int64)
    sold=np.zeros(m,dtype=np.int64); lost=sold.copy(); stockdays=sold.copy(); invsum=sold.copy(); orders=sold.copy(); received=sold.copy()
    hist=[]
    for i in range(h):
        A=arrivals[i]; received+=A; pending-=A; inv+=A
        B=np.minimum(D[:,i],inv); U=D[:,i]-B; inv-=B; IP=inv+pending
        if policy=='sQ':q=np.where(IP<=a,b,0)
        elif policy=='sS':q=np.where(IP<=a,b-IP,0)
        else:q=np.maximum(0,b-IP) if (i+1)%a==0 else np.zeros(m,dtype=np.int64)
        arrivals[i+lead]+=q; pending+=q; sold+=B; lost+=U; stockdays+=U>0; invsum+=inv; orders+=q>0
        assert (inv>=0).all() and (pending>=0).all() and (q>=0).all()
        if trace:hist.append(int(inv[0]))
    total=D.sum(axis=1)
    assert (total==sold+lost).all() and (inv==initial+received-sold).all()
    ordercost=order*orders; holding=hold*invsum; shortage=short*lost
    fr=np.divide(sold,total,out=np.ones(m),where=total!=0)*100
    results=dict(cost=ordercost+holding+shortage,fr=fr,stockout=stockdays/h*100,inv=invsum/h,revenue=250000*sold,profit=100000*sold-ordercost-holding,orders=orders,ordercost=ordercost,holding=holding,shortage=shortage,lost=lost)
    return dict(policy=policy,a=a,b=b,**{k:float(v.mean()) for k,v in results.items()},trace=hist)
