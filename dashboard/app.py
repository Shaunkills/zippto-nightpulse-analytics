from pathlib import Path
import base64,sqlite3,json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
P=Path(__file__).resolve().parents[1]
st.set_page_config(page_title='Zippto | Night Intelligence',page_icon='🌙',layout='wide')
@st.cache_data
def load():
    d = pd.read_parquet(P/'data/delivered_orders.parquet')
    f = pd.read_parquet(P/'data/store_nights.parquet')
    u = pd.read_parquet(P/'data/assigned_users.parquet')
    cost = json.loads((P/'data/cost_sheet.json').read_text(encoding='utf-8'))
    d['goods_margin_revenue'] = cost['gross_margin_on_goods'] * (d.gmv - d.discount)
    d['net_revenue'] = d.goods_margin_revenue + d.delivery_fee
    d['variable_cm'] = d.net_revenue - d.rider_cost_per_order - cost['packaging_cost_per_order']
    return d, f, u
d,f,u=load();d=d[d.since_launch];BLUE='#315C84';TEAL='#0D827C';RED='#B45154';NAVY='#14263A'
st.markdown('''<style>[data-testid="stAppViewContainer"]{background:#F7F9F9}[data-testid="stSidebar"]{background:#F0F4F4}.block-container{max-width:1450px;padding-top:1.4rem}[data-testid="stMetric"]{background:#FFFFFF;padding:16px;border:1px solid #D9E2E2;border-radius:10px}[data-testid="stMetricValue"],[data-testid="stMetricValue"]>div{font-size:1.6rem !important;text-overflow:clip !important;white-space:normal !important;overflow:visible !important}[data-testid="stPlotlyChart"]{background:white;border:1px solid #E3E8E7;border-radius:10px}.headline{font-size:2.4rem;font-weight:760;line-height:1.14;color:#14263A}.eyebrow{color:#0D827C;font-weight:700;letter-spacing:.12em;font-size:.75rem}.scooter{max-width:360px;width:100%;transition:transform .35s;transform:perspective(800px) rotateY(-8deg)}.scooter:hover{transform:perspective(800px) rotateY(9deg) rotateX(4deg) scale(1.03)}</style>''',unsafe_allow_html=True)
with st.sidebar:
 st.markdown('### ZIPPTO · NIGHTPULSE');st.caption('AFTER-DARK OPERATIONS & ECONOMICS')
 cities=st.multiselect('City',sorted(d.city.unique()),default=sorted(d.city.unique()))
 weeks=st.multiselect('Week',sorted(d.week.unique()),default=sorted(d.week.unique()),format_func=lambda x:pd.Timestamp(x).strftime('%d %b %Y'))
 bands=st.multiselect('Window',['Day','Night'],default=['Day','Night'])
 groups=st.multiselect('Experiment arm',['control','free_delivery'],default=['control','free_delivery'])
 st.caption('All charts respond to city, week, window and group filters. Experiment metrics use all assigned users.')
a,b=st.columns([1.8,1])
with a:
 end_dt=pd.Timestamp(d.date.max()).strftime('%d %B %Y')
 st.markdown(f'<div class="eyebrow">ZIPPTO · NIGHTPULSE</div><div class="headline">Night operations,<br>measured clearly.</div><p>Executive view · 28 September 2026 – {end_dt} · IST</p>',unsafe_allow_html=True)
with b:
 img=base64.b64encode((P/'assets/scooter.png').read_bytes()).decode();st.markdown(f'<img class="scooter" alt="Illustrated delivery scooter" src="data:image/png;base64,{img}">',unsafe_allow_html=True)
if not all([cities,weeks,bands,groups]):st.info('Choose at least one item in every filter.');st.stop()
x=d[d.city.isin(cities)&d.week.isin(weeks)&d.experiment_group.isin(groups)&d.night.map({True:'Night',False:'Day'}).isin(bands)]
fx=f[f.city.isin(cities)&f.week.isin(weeks)];allnight=d[d.city.isin(cities)&d.week.isin(weeks)&d.night];xn=x[x.night]
alloc={}
if 'Night' in bands:
 for (city,week),z in fx.groupby(['city','week']):
  nall=allnight[allnight.city.eq(city)&allnight.week.eq(week)];nsel=xn[xn.city.eq(city)&xn.week.eq(week)]
  share=1 if len(groups)==2 else (len(nsel)/len(nall) if len(nall) else 0)
  alloc[(city,week)]=z.night_cost.sum()*share
fixed=sum(alloc.values());cm=x.variable_cm.sum()-fixed
values=[('Orders',f'{len(x):,}'),('GMV',f'₹{x.gmv.sum()/1e5:,.2f}L'),('AOV',f'₹{x.gmv.mean():,.2f}' if len(x) else 'N/A'),('CM/order',f'₹{cm/len(x):,.2f}' if len(x) else 'N/A'),('Repeat',f'{100*x.groupby("customer_id").size().ge(2).mean():.2f}%' if len(x) else 'N/A'),('On-time',f'{100*x.on_time.mean():.2f}%' if x.on_time.notna().any() else 'N/A')]
for row in (values[:3],values[3:]):
 for col,(name,val) in zip(st.columns(3),row):col.metric(name,val)
st.markdown(f'<div style="background:#FFFFFF;border:1px solid #D9E2E2;border-left:4px solid {TEAL};border-radius:8px;padding:10px 16px;margin:8px 0 14px 0;font-size:1.05rem;color:{NAVY}"><strong>Total CM: ₹{cm:,.2f}</strong> &nbsp;|&nbsp; <strong>Allocated night-store costs: ₹{fixed:,.2f}</strong></div>',unsafe_allow_html=True)
def look(fig):
 fig.update_layout(height=350,paper_bgcolor='white',plot_bgcolor='white',font=dict(color=NAVY,size=12),margin=dict(l=20,r=20,t=50,b=35),legend=dict(orientation='h',y=-.23));fig.update_yaxes(gridcolor='#EEF2F2');return fig
T1,T2,T3,T4=st.tabs(['Overview','City economics','Experiment','Order explorer'])
with T1:
 a,b=st.columns([1.5,1])
 with a:
  z=x.groupby(['week','night']).size().reset_index(name='orders');z['Window']=z.night.map({True:'Night',False:'Day'});fig=px.line(z,x='week',y='orders',color='Window',markers=True,title='Weekly delivered orders',color_discrete_map={'Day':BLUE,'Night':TEAL});st.plotly_chart(look(fig),width='stretch')
 with b:
  mix=x.night.value_counts().reindex([False,True],fill_value=0);fig=go.Figure(go.Pie(labels=['Day','Night'],values=mix.values,hole=.67,marker_colors=[BLUE,TEAL],textposition='outside',texttemplate='%{label}<br>%{percent:.2%}',hoverinfo='label+percent+value',automargin=True));fig.update_layout(title='Day / night mix');st.plotly_chart(look(fig),width='stretch')
 a,b=st.columns(2)
 with a:
  g=x.groupby('city',as_index=False).gmv.sum().sort_values('gmv');fig=px.bar(g,x='gmv',y='city',orientation='h',text='gmv',title='GMV by city',color_discrete_sequence=[BLUE]);fig.update_traces(texttemplate='₹%{x:,.0f}',textposition='outside');st.plotly_chart(look(fig),width='stretch')
 with b:
  h=x.groupby('hour').size().reset_index(name='orders');h['Window']=h.hour.lt(4).map({True:'Night',False:'Day'});fig=px.bar(h,x='hour',y='orders',color='Window',title='Orders by hour (IST)',color_discrete_map={'Day':BLUE,'Night':TEAL},category_orders={'Window':['Day','Night']});fig.update_layout(barmode='stack');fig.update_xaxes(dtick=2);st.plotly_chart(look(fig),width='stretch')
with T2:
 g=x.groupby(['city','night'],as_index=False).agg(orders=('order_id','size'),gmv=('gmv','sum'),variable_cm=('variable_cm','sum'),on_time=('on_time','mean'));g['fixed_cost']=g.apply(lambda z:sum(v for (c,w),v in alloc.items() if c==z.city) if z.night else 0,axis=1);g['cm_order']=(g.variable_cm-g.fixed_cost)/g.orders;g['Window']=g.night.map({True:'Night',False:'Day'})
 fig=px.bar(g,x='city',y='cm_order',color='Window',barmode='group',text='cm_order',title='Contribution margin per order',color_discrete_map={'Day':BLUE,'Night':RED});fig.update_traces(texttemplate='₹%{y:,.1f}',textposition='outside');fig.add_hline(y=0,line_color='#777');st.plotly_chart(look(fig),width='stretch')
 a,b=st.columns(2)
 with a:
  h=x.groupby('hour',as_index=False).gmv.mean();st.plotly_chart(look(px.line(h,x='hour',y='gmv',markers=True,title='AOV by hour',color_discrete_sequence=[TEAL])),width='stretch')
 with b:
  s=x.groupby('city',as_index=False).on_time.mean();s.on_time*=100;fig=px.bar(s,x='city',y='on_time',text='on_time',title='On-time delivery (%)',color_discrete_sequence=[TEAL]);fig.update_traces(texttemplate='%{y:.1f}%',textposition='outside');fig.update_yaxes(range=[0,105]);st.plotly_chart(look(fig),width='stretch')
 st.subheader('City economics summary')
 g_num_cols=['gmv','variable_cm','on_time','fixed_cost','cm_order']
 g_display=g.copy();g_display[g_num_cols]=g_display[g_num_cols].round(2)
 st.dataframe(g_display,width='stretch',hide_index=True,column_config={c:st.column_config.NumberColumn(format='%.2f') for c in g_num_cols})
with T3:
 st.caption('Intention-to-treat night outcomes across assigned users (including zero-order users). Not affected by the Day/Night filter.')
 n=d[d.city.isin(cities)&d.week.isin(weeks)&d.night].groupby('customer_id').agg(orders=('order_id','size'),gmv=('gmv','sum'),variable_cm=('variable_cm','sum')).reset_index();base=u[u.experiment_group.isin(groups)][['customer_id','experiment_group']];z=base.merge(n,on='customer_id',how='left',validate='one_to_one').fillna({'orders':0,'gmv':0,'variable_cm':0});z['converted']=z.orders.gt(0).astype(int)
 ag=z.groupby('experiment_group',as_index=False).agg(assigned=('customer_id','size'),frequency=('orders','mean'),conversion=('converted','mean'),variable_cm_user=('variable_cm','mean'))
 a,b=st.columns(2)
 with a:
  fig_freq=px.bar(ag,x='experiment_group',y='frequency',text='frequency',title='Orders per assigned user',color='experiment_group',color_discrete_map={'control':BLUE,'free_delivery':TEAL})
  fig_freq.update_traces(texttemplate='%{y:.2f}',textposition='auto')
  st.plotly_chart(look(fig_freq),width='stretch')
 with b:
  fig_vcm=px.bar(ag,x='experiment_group',y='variable_cm_user',text='variable_cm_user',title='Variable CM per assigned user',color='experiment_group',color_discrete_map={'control':BLUE,'free_delivery':RED})
  fig_vcm.update_traces(texttemplate='₹%{y:,.2f}',textposition='auto')
  st.plotly_chart(look(fig_vcm),width='stretch')
 ag_num_cols=['frequency','conversion','variable_cm_user']
 ag_display=ag.copy();ag_display[ag_num_cols]=ag_display[ag_num_cols].round(2)
 st.dataframe(ag_display,width='stretch',hide_index=True,column_config={c:st.column_config.NumberColumn(format='%.2f') for c in ag_num_cols});st.caption('Statistical tests, confidence intervals, city-balance checks and weekly novelty are documented in Notebook 2.')
with T4:
 cols=['order_id','placed_ist','city','experiment_group','gmv','discount','refund_amount','net_revenue','rider_cost_per_order','variable_cm']
 t4_num_cols=['gmv','discount','refund_amount','net_revenue','rider_cost_per_order','variable_cm']
 t4_display=x[cols].sort_values('placed_ist',ascending=False).head(2500).copy();t4_display[t4_num_cols]=t4_display[t4_num_cols].round(2)
 st.dataframe(t4_display,width='stretch',hide_index=True,column_config={c:st.column_config.NumberColumn(format='%.2f') for c in t4_num_cols})
 st.download_button('Download filtered CSV',x[cols].to_csv(index=False).encode(),file_name='zippto_filtered.csv',mime='text/csv')
