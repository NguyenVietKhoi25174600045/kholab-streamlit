from pathlib import Path
import json
import pandas as pd
import numpy as np
import streamlit as st
import model
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
st.set_page_config(page_title='KhoLab • Mô phỏng tồn kho',page_icon='📦',layout='wide')
st.markdown("""<style>
[data-testid="stSidebar"] {background:#102b41}
[data-testid="stSidebar"] * {color:#e8f3f5}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {background:#21455d;border-radius:6px}
[data-testid="stMetric"]{background:white;border:1px solid #dbe4eb;border-radius:12px;padding:16px}
[data-testid="stMetricValue"]{color:#087f80;font-weight:700}
h1,h2,h3{letter-spacing:-.025em}
.stButton button[kind="primary"]{font-weight:700}
</style>""",unsafe_allow_html=True)
@st.cache_data
def load():
    return json.loads((DATA/'summary.json').read_text(encoding='utf-8'))
d=load(); w=d['winner']; names=model.NAMES
def fmt(x,n=2):
    return f'{x:,.{n}f}'.replace(',','@').replace('.',',').replace('@','.')
def metric(rows,target=95):
    return pd.DataFrame([{'Chính sách':names[r['policy']], 'Tham số':f"{r['a']}; {r['b']}",'Chi phí (triệu đ)':r['cost']/1e6,'Fill Rate (%)':r['fr'],'Ngày thiếu (%)':r['stockout'],'Tồn TB (SP)':r['inv'],'Lần đặt':r['orders'],'Doanh thu (triệu đ)':r['revenue']/1e6,'Lợi nhuận (triệu đ)':r['profit']/1e6,'Đạt mục tiêu':'Đạt' if r['fr']>=target else 'Chưa đạt'} for r in rows])
def table(rows,target=95):
    st.dataframe(metric(rows,target).round(2),hide_index=True,width='stretch')
def csv_download(name,file):
    st.download_button(name,(DATA/file).read_bytes(),file_name=file,mime='text/csv')
def heading(title,desc):
    st.title(title);st.caption(desc)
with st.sidebar:
    st.title('📦 KhoLab')
    st.caption('Phòng thực nghiệm · UNETI')
    page=st.radio('Điều hướng',['Tổng quan','Mô phỏng nhu cầu','So sánh chính sách','Tối ưu tham số','Phân tích độ nhạy','Mô phỏng tương tác','Phương pháp & dữ liệu'],label_visibility='collapsed')
    st.divider()
    st.caption('Học phần Mô phỏng ngẫu nhiên ứng dụng')
    st.caption('Dữ liệu tổng hợp • Không phải dữ liệu doanh nghiệp thật')
if page=='Tổng quan':
    heading('Mô phỏng nhu cầu & tối ưu tồn kho','Tai nghe Bluetooth · 365 ngày năm 2027 · 1.000 lần lặp Monte Carlo · 42 tổ hợp')
    a,b,c,e=st.columns(4)
    a.metric('Nhu cầu thực nghiệm',fmt(d['annual_mean'],0)+' SP')
    b.metric('Chi phí tối ưu',fmt(w['cost']/1e6)+' tr.đ')
    c.metric('Fill Rate tối ưu',fmt(w['fr'])+'%')
    e.metric('Giảm chi phí',fmt((1-w['cost']/d['base'][1]['cost'])*100)+'%')
    a,b=st.columns([1.5,1])
    with a:
        st.subheader('Hiệu quả chi phí')
        df=pd.DataFrame({'Chính sách':[names[r['policy']] for r in d['base']],'Cơ sở':[r['cost']/1e6 for r in d['base']],'Tối ưu':[r['cost']/1e6 for r in d['opts']]}).set_index('Chính sách')
        st.bar_chart(df,color=['#a7bfd1','#087f80'],y_label='Triệu đồng/năm')
    with b:
        st.subheader('Phương án đề xuất')
        st.success('(s, S) = (120; 250) — đạt mục tiêu 95%')
        x,y=st.columns(2);x.metric('Điểm đặt lại s',120);y.metric('Mức mục tiêu S',250)
        st.progress(w['fr']/100,text=f"Fill Rate {fmt(w['fr'])}%")
        st.caption('Chi phí thấp nhất trong 42 ứng viên. Khoảng tin cậy chênh lệch ghép cặp với (s,Q) chứa 0.')
    st.subheader('So sánh Fill Rate')
    table(d['opts'])
elif page=='Mô phỏng nhu cầu':
    heading('Mô phỏng nhu cầu','Phân phối Poisson hợp thành: số đơn và số sản phẩm từng đơn')
    a,b,c=st.columns(3)
    a.metric('Kỳ vọng lý thuyết','11.197,2 SP');b.metric('Thực nghiệm',fmt(d['annual_mean'])+' SP');c.metric('Sai lệch',fmt(abs(d['annual_mean']-11197.2)/11197.2*100,3)+'%')
    st.image(str(DATA/'fig41.webp'),caption='Nhu cầu theo ngày và phân bố thực nghiệm')
    st.dataframe(pd.DataFrame([{'Loại ngày':['Ngày thường','Cuối tuần','Khuyến mãi'][i],'Số ngày':r['n'],'λ':[20,26,60][i],'Kỳ vọng (SP/ngày)':[28,36.4,84][i],'TB mô phỏng':r['mean'],'ĐLC mô phỏng':r['sd']} for i,r in enumerate(d['stats'])]).round(2),hide_index=True)
    st.caption('X nhận 1, 2, 3 với xác suất 0,7; 0,2; 0,1. E(X)=1,4; E(X²)=2,4.')
elif page=='So sánh chính sách':
    heading('So sánh chính sách nhập hàng','Cùng 1.000 đường nhu cầu cho ba chính sách')
    mode=st.radio('Bộ tham số',['Cơ sở','Tối ưu'],horizontal=True)
    rows=d['base'] if mode=='Cơ sở' else d['opts']
    table(rows)
    if mode=='Cơ sở':st.warning('Cả ba cấu hình cơ sở chưa đạt Fill Rate 95%.')
    else: st.success('Cả ba bộ tối ưu đều đạt Fill Rate 95%.')
    st.image(str(DATA/'fig43.webp'),caption='Cơ cấu chi phí và Fill Rate của bộ cơ sở')
    st.image(str(DATA/'fig42.webp'),caption='Tồn cuối ngày trong đường mô phỏng đầu tiên – bộ cơ sở')
    csv_download('Tải CSV cơ sở','chinh_sach_co_so.csv')
elif page=='Tối ưu tham số':
    heading('Tối ưu tham số','Duyệt 42 tổ hợp và chọn chi phí nhỏ nhất trong lưới khả thi')
    c1,c2,c3=st.columns(3)
    p=c1.selectbox('Chính sách',['Tất cả',*names.values()])
    target=c2.number_input('Fill Rate mục tiêu (%)',0.,100.,95.,0.1)
    only=c3.checkbox('Chỉ hiện bộ đạt mục tiêu',True)
    rows=sorted([r for r in d['grid'] if p=='Tất cả' or names[r['policy']]==p],key=lambda r:r['cost'])
    feasible=[r for r in rows if r['fr']>=target]
    if feasible:
        r=feasible[0];st.success(f"{len(feasible)} bộ khả thi · {names[r['policy']]} ({r['a']}; {r['b']}) · {fmt(r['cost']/1e6)} triệu đ/năm · FR {fmt(r['fr'])}%")
    else:st.warning('Không có ứng viên đạt mục tiêu trong lưới.')
    if only:rows=feasible
    if rows:table(rows,target)
    st.image(str(DATA/'fig44.png'),caption='Grid Search và độ nhạy (số liệu báo cáo, mục tiêu 95%)')
    csv_download('Tải 42 tổ hợp CSV','grid_search.csv')
elif page=='Phân tích độ nhạy':
    heading('Phân tích độ nhạy','Giữ nguyên bộ tham số tối ưu của mỗi họ chính sách')
    scenarios=list(dict.fromkeys(r['scenario'] for r in d['sensitivity']))
    labels={s:('Chi phí thiếu hàng +50%' if s=='Thiếu hàng +50%' else s) for s in scenarios}
    pick=st.selectbox('Kịch bản',scenarios,format_func=lambda s:labels[s])
    rows=[r for r in d['sensitivity'] if r['scenario']==pick]
    table(rows)
    if any(r['fr']<95 for r in rows):st.warning('Có chính sách không đáp ứng mục tiêu 95%; cần tái tối ưu.')
    else:st.success('Cả ba chính sách đạt mục tiêu 95%.')
    chart=pd.DataFrame([{'Kịch bản':labels[r['scenario']],'Chính sách':names[r['policy']],'FR':r['fr']} for r in d['sensitivity']]).pivot(index='Kịch bản',columns='Chính sách',values='FR').reindex([labels[s] for s in scenarios])
    st.bar_chart(chart,y_label='Fill Rate (%)',color=['#2c6089','#347d73','#c18136'])
    csv_download('Tải CSV độ nhạy','do_nhay.csv')
elif page=='Mô phỏng tương tác':
    heading('Phòng mô phỏng tương tác','Chạy trực tiếp bằng NumPy, không ghi đè kết quả báo cáo')
    st.info('Giữ nguyên năm 2027, phân phối lượng mua, giá nhập 150.000 đ/SP và giá bán 250.000 đ/SP. Kết quả báo cáo và kết quả chạy thử được tách riêng.')
    with st.form('parameters'):
        a,b,c=st.columns(3)
        lam=a.number_input('λ ngày thường',0.,50.,20.,.5)
        wk=b.number_input('Hệ số cuối tuần',0.,3.,1.3,.1)
        pr=c.number_input('Hệ số khuyến mãi',0.,5.,3.,.1)
        lead=a.number_input('Lead time (ngày)',1,30,3)
        initial=b.number_input('Tồn kho đầu kỳ',0,1000,100)
        runs=c.number_input('Số lần mô phỏng',2,1000,1000)
        seed=a.number_input('Seed',0,4294967295,42)
        hold=b.number_input('Chi phí lưu kho (đ/SP/ngày)',0,1000000,500,100)
        order=c.number_input('Chi phí đặt hàng (đ/lần)',0,100000000,100000,10000)
        short=a.number_input('Chi phí thiếu hàng (đ/SP)',0,10000000,100000,10000)
        target=b.number_input('Fill Rate mục tiêu (%)',0.,100.,95.,.1)
        mode=c.selectbox('Chế độ',['Ba chính sách cơ sở','Ba bộ đã tối ưu','Tìm lại 42 tổ hợp'])
        with st.expander('Tùy chỉnh bộ cơ sở'):
            a,b,c=st.columns(3)
            sa=a.number_input('(s,Q) · s',0,1000,60);qa=a.number_input('(s,Q) · Q',1,2000,150)
            sb=b.number_input('(s,S) · s',0,1000,60);Sb=b.number_input('(s,S) · S',1,2000,200)
            t=c.number_input('(T,S) · T',1,365,7);Sc=c.number_input('(T,S) · S',1,2000,250)
        submit=st.form_submit_button('Chạy mô phỏng',type='primary')
    if submit:
        try:
            if mode=='Ba chính sách cơ sở' and Sb<=sb:raise ValueError('S phải lớn hơn s trong chính sách (s,S).')
            configs=model.GRID if mode=='Tìm lại 42 tổ hợp' else model.OPT if mode=='Ba bộ đã tối ưu' else [('sQ',sa,qa),('sS',sb,Sb),('TS',t,Sc)]
            with st.spinner('Đang mô phỏng…'):
                D=model.demand(runs,seed,lam,wk,pr)
                kw=dict(lead=lead,initial=initial,hold=hold,order=order,short=short)
                results=[model.simulate(D,*r,**kw) for r in configs]
                feasible=sorted([r for r in results if r['fr']>=target],key=lambda r:r['cost'])
                best=feasible[0] if feasible else None
                shown=[next((r for r in feasible if r['policy']==p),max((r for r in results if r['policy']==p),key=lambda r:r['fr'])) for p in names] if mode=='Tìm lại 42 tổ hợp' else results
                traces={names[r['policy']]:model.simulate(D[:1],r['policy'],r['a'],r['b'],**kw,trace=True)['trace'] for r in shown}
                st.session_state['lab']=(results,shown,best,traces,float(D.sum(axis=1).mean()),target)
        except (ValueError,MemoryError) as exc:st.error(str(exc))
    if 'lab' in st.session_state:
        results,shown,best,traces,annual,target=st.session_state['lab']
        st.subheader('Kết quả chạy thử gần nhất')
        st.metric('Nhu cầu trung bình (SP/năm)',fmt(annual))
        if best:st.success(f"Phương án tốt nhất khả thi: {names[best['policy']]} ({best['a']}; {best['b']}) · {fmt(best['cost']/1e6)} triệu đ · FR {fmt(best['fr'])}%")
        else:st.warning('Không có bộ tham số đạt mục tiêu đã nhập.')
        table(shown,target)
        st.line_chart(pd.DataFrame(traces,index=range(1,366)),x_label='Ngày',y_label='Tồn cuối ngày (SP)')
        if len(results)>3:
            with st.expander('Toàn bộ 42 tổ hợp chạy thử'):table(sorted(results,key=lambda r:r['cost']),target)
        st.download_button('Tải CSV kết quả chạy thử',metric(results,target).to_csv(index=False).encode('utf-8-sig'),'mo_phong_thu_nghiem.csv','text/csv')
else:
    heading('Phương pháp & dữ liệu','Mô phỏng ngẫu nhiên ứng dụng — đề tài nhóm')
    st.markdown('''**Quy trình:** Poisson hợp thành → cập nhật kho theo ngày → Monte Carlo → Grid Search → phân tích độ nhạy.
    
- Vị thế tồn kho = tồn cuối ngày + hàng đang chờ nhận.
- Chi phí quản lý = chi phí đặt + lưu kho + cơ hội thiếu hàng.
- Fill Rate = số SP bán được / tổng nhu cầu × 100%.
- Lợi nhuận hoạt động = doanh thu − giá vốn − lưu kho − đặt hàng; không trừ chi phí thiếu hàng lần nữa.
    
Dữ liệu và chi phí là giả định nghiên cứu, không phải số liệu bán hàng thực tế.
''')
    st.subheader('Kết quả và mã nguồn')
    for label,file in [('Kết quả tổng hợp','summary.json'),('Chính sách cơ sở','chinh_sach_co_so.csv'),('Grid Search','grid_search.csv'),('Độ nhạy','do_nhay.csv'),('Kiểm tra độc lập','kiem_tra_doc_lap.csv')]:
        st.download_button('Tải '+label,(DATA/file).read_bytes(),file)
    st.download_button('Tải mã Python báo cáo',(ROOT/'sim_report.py').read_bytes(),'sim_report.py')
    st.markdown('''**Tài liệu tham khảo chính**  
- [Law (2019) — How to build valid and credible simulation models](https://www.informs-sim.org/wsc19papers/146.pdf)
- [NIST — Confidence limits for the mean](https://www.itl.nist.gov/div898/handbook/eda/section3/eda352.htm)
- [Siegrist — Compound Poisson processes](https://www.randomservices.org/random/poisson/Compound.html)
- [MIT OCW — Inventory Management](https://ocw.mit.edu/courses/esd-260j-logistics-systems-fall-2006/8b53c45fd26ffff706d815131e8d177e_lect11.pdf)
''')
st.divider(); st.caption('KhoLab · Dữ liệu mô phỏng tổng hợp · UNETI')
