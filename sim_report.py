# Mô phỏng nhu cầu và tồn kho; chạy: python sim_report.py
# Cài thư viện: pip install numpy==2.3.5 scipy matplotlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import csv,json
from datetime import date,timedelta
from itertools import product
from pathlib import Path
from scipy.stats import t as student
OUT=Path(__file__).resolve().parent/'ket_qua_mo_phong'
OUT.mkdir(exist_ok=True)
M,H=1000,365
dates=[date(2027,1,1)+timedelta(days=i) for i in range(H)]
kind=np.array([2 if (d.month,d.day) in [(11,11),(12,12)] else 1 if d.weekday()>=5 else 0 for d in dates])
lam=np.array([20,26,60])[kind]
def demand(seed,scale=1):
    rng=np.random.default_rng(seed)
    orders=rng.poisson(lam*scale,size=(M,H))
    indices=np.repeat(np.arange(M*H),orders.ravel())
    quantities=rng.choice([1,2,3],size=indices.size,p=[.7,.2,.1])
    return np.bincount(indices,weights=quantities,minlength=M*H).astype(int).reshape(M,H)
def simulate(D,policy,a,b,L=3,cu=100000,trace=False):
    # Ràng buộc đầu vào: bảo vệ khi tái sử dụng mô hình với tham số khác.
    if not isinstance(D,np.ndarray) or D.ndim!=2 or not D.size or not np.issubdtype(D.dtype,np.integer) or np.any(D<0):
        raise ValueError("D phải là ma trận nhu cầu nguyên không âm, không rỗng.")
    if policy not in ('sQ','sS','TS'):
        raise ValueError("Chính sách không hợp lệ.")
    if not all(isinstance(v,(int,np.integer)) for v in (a,b,L)) or L<1 or b<=0 or a<0 or cu<0 or not np.isfinite(cu):
        raise ValueError("Tham số tồn kho hoặc chi phí không hợp lệ.")
    if (policy=='TS' and a<1) or (policy=='sS' and b<=a):
        raise ValueError("T phải dương; S phải lớn hơn s.")
    m,horizon=D.shape
    inv=np.full(m,100);pending=np.zeros(m,dtype=int)
    arrivals=np.zeros((horizon+L,m),dtype=int)
    sold=np.zeros(m,dtype=int);lost=sold.copy();stockdays=sold.copy();invsum=sold.copy();norders=sold.copy();received=sold.copy()
    hist=[]
    for i in range(horizon):
        A=arrivals[i];received+=A
        pending-=A;inv+=A
        B=np.minimum(D[:,i],inv);U=D[:,i]-B;inv-=B
        IP=inv+pending
        if policy=='sQ':q=np.where(IP<=a,b,0)
        elif policy=='sS':q=np.where(IP<=a,b-IP,0)
        else:q=np.maximum(0,b-IP) if (i+1)%a==0 else np.zeros(m,dtype=int)
        arrivals[i+L]+=q;pending+=q
        sold+=B;lost+=U;stockdays+=U>0;invsum+=inv;norders+=q>0
        assert np.all(inv>=0) and np.all(pending>=0) and np.all(q>=0)
        if trace:hist.append(inv[0])
    total=D.sum(axis=1)
    assert np.all(total==sold+lost) and np.all(inv==100+received-sold)
    ordercost=100000*norders;holding=500*invsum;shortage=cu*lost
    cost=ordercost+holding+shortage
    fr=np.divide(sold,total,out=np.ones(m),where=total!=0)*100
    return dict(cost=cost,fr=fr,stockout=stockdays/horizon*100,inv=invsum/horizon,revenue=250000*sold,profit=100000*sold-ordercost-holding,orders=norders,ordercost=ordercost,holding=holding,shortage=shortage,lost=lost,trace=hist)
def summarize(x):
    return {k:float(np.mean(v)) for k,v in x.items() if k!='trace'}
def ci(v):
    mean=np.mean(v);half=student.ppf(.975,len(v)-1)*np.std(v,ddof=1)/np.sqrt(len(v))
    return [float(mean-half),float(mean+half)]
def row(D,policy,a,b,**kw):
    x=simulate(D,policy,a,b,**kw)
    return dict(policy=policy,a=a,b=b,**summarize(x),cost_ci=ci(x['cost']),fr_ci=ci(x['fr']))
def savecsv(name,rows):
    with open(OUT/name,'w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def run():
    D=demand(42)
    base=[('sQ',60,150),('sS',60,200),('TS',7,250)]
    B=[row(D,*a) for a in base]
    grid=[('sQ',s,q) for s,q in product([60,80,100,120,140],[100,150,200])]+[('sS',s,S) for s,S in product([60,80,100,120,140],[180,200,250])]+[('TS',t,S) for t,S in product([3,5,7],[180,200,250,300])]
    G=[row(D,*a) for a in grid]
    opts=[]
    for pol in ['sQ','sS','TS']:
        feasible=[r for r in G if r['policy']==pol and r['fr']>=95]
        opts.append(min(feasible,key=lambda r:r['cost']) if feasible else None)
    candidates=[r for r in G if r['fr']>=95]
    if not candidates:
        raise ValueError("Không có ứng viên đạt Fill Rate 95%; cần mở rộng lưới.")
    winner=min(candidates,key=lambda r:r['cost'])
    w=(winner['policy'],winner['a'],winner['b'])
    valid=row(demand(43),*w)
    S=[]
    for label,ds,L,cu in [('Cơ sở',D,3,100000),('Nhu cầu +20%',demand(44,1.2),3,100000),('Lead time 5 ngày',D,5,100000),('Thiếu hàng +50%',D,3,150000)]:
      for o in opts:
       if o:
        r=row(ds,o['policy'],o['a'],o['b'],L=L,cu=cu);S.append(dict(scenario=label,**r))
    annual=D.sum(axis=1)
    stats=[dict(kind=k,n=int((kind==k).sum()),mean=float(D[:,kind==k].mean()),sd=float(D[:,kind==k].std(ddof=1))) for k in range(3)]
    data=dict(numpy=np.__version__,annual_mean=float(annual.mean()),annual_sd=float(annual.std(ddof=1)),annual_ci=ci(annual),stats=stats,base=B,grid=G,opts=opts,winner=winner,validation=valid,sensitivity=S,feasible=sum(r['fr']>=95 for r in G),feasible_by={p:sum(r['fr']>=95 and r['policy']==p for r in G) for p in ['sQ','sS','TS']})
    # So sánh ghép cặp trên cùng 1.000 đường nhu cầu
    q=opts[0]
    if q is not None:
        v=simulate(D,q['policy'],q['a'],q['b'])['cost']-simulate(D,*w)['cost']
        data['paired_cost_difference_sQ_minus_winner']={'mean':float(v.mean()),'ci95':ci(v)}
    (OUT/'summary.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    savecsv('grid_search.csv',G);savecsv('chinh_sach_co_so.csv',B);savecsv('do_nhay.csv',S);savecsv('kiem_tra_doc_lap.csv',[valid])
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    colors=['#2c6089','#347d73','#c18136']
    names={'sQ':'(s, Q)','sS':'(s, S)','TS':'(T, S)'}
    def finish(fig,f,rect=None):
        fig.tight_layout(rect=rect);fig.savefig(OUT/f,dpi=250,bbox_inches='tight');plt.close(fig)
    fig,axs=plt.subplots(2,1,figsize=(8.2,5.8),gridspec_kw={'height_ratios':[1,1]})
    axs[0].plot(np.arange(1,H+1),D[0],color=colors[0],lw=.8);axs[0].scatter(np.where(kind==2)[0]+1,D[0,kind==2],color=colors[2],label='Khuyến mãi',zorder=3);axs[0].set(xlabel='Ngày',ylabel='Nhu cầu (SP)');axs[0].legend(loc='lower center',bbox_to_anchor=(0.5,1.02),frameon=False,fontsize=9)
    for k,n,c in zip(range(3),['Ngày thường','Cuối tuần','Khuyến mãi'],colors):
        axs[1].hist(D[:,kind==k].ravel(),bins=np.arange(0,150,3),density=True,histtype='step',label=n,color=c,lw=1.6)
    axs[1].set(xlabel='Nhu cầu ngày (SP)',ylabel='Mật độ thực nghiệm');axs[1].legend(loc='lower center',bbox_to_anchor=(0.5,1.02),ncol=3,frameon=False,fontsize=9)
    finish(fig,'fig41.png')
    fig,axs=plt.subplots(3,1,figsize=(7.4,5.0),sharex=True)
    for ax,p,c in zip(axs,base,colors):
        z=simulate(D[:1],*p,trace=True)['trace'];ax.step(np.arange(1,H+1),z,where='post',color=c,lw=.9);ax.set_ylabel('SP');ax.set_title(names[p[0]],loc='left',fontsize=10);ax.set_ylim(0,300);ax.grid(alpha=.2)
    axs[-1].set_xlabel('Ngày');finish(fig,'fig42.png')
    fig,axs=plt.subplots(1,2,figsize=(9,4.5));labels=[names[r['policy']] for r in B];bottom=np.zeros(3)
    for k,l,c in [('ordercost','Đặt hàng','#4977a0'),('holding','Lưu kho','#65a69b'),('shortage','Thiếu hàng','#d49b50')]:
        y=np.array([r[k]/1e6 for r in B]);axs[0].bar(labels,y,bottom=bottom,label=l,color=c);bottom+=y
    axs[0].set_ylabel('Triệu đồng/năm');axs[0].legend(loc='lower center',bbox_to_anchor=(0.5,1.02),ncol=3,frameon=False,fontsize=9)
    axs[1].bar(labels,[r['fr'] for r in B],color=colors);axs[1].axhline(95,color='#aa3434',ls='--',label='Mục tiêu 95%');axs[1].set_ylim(0,105);axs[1].set_ylabel('Fill Rate (%)');axs[1].legend(loc='lower center',bbox_to_anchor=(0.5,1.02),frameon=False,fontsize=9)
    for i,r in enumerate(B):axs[1].text(i,r['fr']-3,f"{r['fr']:.1f}%",ha='center',va='top',color='white',fontsize=10,fontweight='bold')
    finish(fig,'fig43.png')
    fig,axs=plt.subplots(1,2,figsize=(9,4.5))
    for p,c in zip(names,colors):
        rs=[r for r in G if r['policy']==p];axs[0].scatter([r['fr'] for r in rs],[r['cost']/1e6 for r in rs],label=names[p],color=c,marker={'sQ':'o','sS':'s','TS':'^'}[p],alpha=.8,s=23)
    axs[0].axvline(95,ls='--',color='#aa3434',label='Mục tiêu 95%');axs[0].scatter(winner['fr'],winner['cost']/1e6,marker='*',s=110,color='black',label='Chọn');axs[0].set(xlabel='Fill Rate (%)',ylabel='Chi phí (triệu đồng/năm)')
    scenarios=list(dict.fromkeys(r['scenario'] for r in S)); x=np.arange(len(scenarios))
    for i,(pol,c) in enumerate(zip(names,colors)):
        rs=[r for r in S if r['policy']==pol]; 
        if rs:axs[1].plot(x,[r['fr'] for r in rs],marker=['o','s','^'][i],linestyle=['--','-',':'][i],markerfacecolor='none',markeredgewidth=1.3,color=c,label=names[pol],zorder=4-i)
    axs[1].axhline(95,ls='--',color='#aa3434');axs[1].set_xticks(x,['Cơ sở','λ +20%','L = 5','cu +50%'],rotation=20);axs[1].set_ylabel('Fill Rate (%)')
    handles, labels = axs[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='upper center',bbox_to_anchor=(0.5,0.99),ncol=5,frameon=False,fontsize=9)
    finish(fig,'fig44.png',rect=(0,0,1,0.91))
    print('Chính sách chọn:',w,'| Chi phí (đồng):',winner['cost'],'| FR (%):',winner['fr'])
    print('Kết quả lưu tại:',OUT)
if __name__=='__main__':run()
