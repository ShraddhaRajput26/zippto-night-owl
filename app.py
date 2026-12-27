import pandas as pd, plotly.express as px, streamlit as st
from pathlib import Path
ROOT = Path(__file__).parent; OUT = ROOT/'outputs'
st.set_page_config(page_title='Zippto Night Owl', layout='wide')
BANDS = ['00-04 night', '04-10', '10-16', '16-22', '22-24']

@st.cache_data
def load():
    d = pd.read_parquet(ROOT/'data/orders_clean.parquet')
    d['hour_band'] = pd.cut(d.hour, [-1, 3, 9, 15, 21, 23], labels=BANDS).astype(str)
    d['week'] = d.week.astype(str).str[:10]
    return d
d = load()

st.title('Zippto Night Owl: do late-night orders make money?')
st.caption('Delivered orders, cleaned, IST. Night = 00:00-04:00. Launch = 28 Sep 2026. Margin = 22% x (GMV - discount) + fee - rider - packaging - night store cost (spread per city).')
s = st.sidebar; s.header('Filters')
period = s.radio('Period', ['Since launch', 'Before launch', 'All 16 weeks'])
if period != 'All 16 weeks': d = d[d.since_launch == (period == 'Since launch')]
for label, col, opts in [('City','city',sorted(d.city.unique())), ('Hour band','hour_band',BANDS),
                         ('Week','week',sorted(d.week.unique())), ('Experiment group','experiment_group',sorted(d.experiment_group.unique()))]:
    pick = s.multiselect(label, opts, placeholder='All')
    if pick: d = d[d[col].isin(pick)]
if d.empty: st.warning('No orders match these filters.'); st.stop()

def kpis(x):
    per_cust = x.groupby('customer_id').size()
    return dict(Orders=len(x), GMV=x.gmv.sum(), AOV=x.gmv.mean(), margin=x.contribution.mean(),
                repeat=100*(per_cust >= 2).mean(), ontime=100*x.on_time.mean())
def table(by):
    return pd.DataFrame([{by: k, **kpis(g)} for k, g in d.groupby(by)]).rename(
        columns={'margin':'Margin/order','repeat':'Repeat %','ontime':'On-time %'})
FMT = {'Orders':'{:,.0f}','GMV':'₹{:,.0f}','AOV':'₹{:,.0f}','Margin/order':'₹{:,.1f}','Repeat %':'{:.1f}','On-time %':'{:.1f}'}

k = kpis(d); c = st.columns(6)
for col, (name, val) in zip(c, [('Orders', f"{k['Orders']:,}"), ('GMV', f"₹{k['GMV']/1e7:.2f} Cr"), ('AOV', f"₹{k['AOV']:.0f}"),
        ('Margin / order', f"₹{k['margin']:.1f}"), ('Repeat rate', f"{k['repeat']:.1f}%"), ('On-time', f"{k['ontime']:.1f}%")]):
    col.metric(name, val)

t1, t2, t3, t4 = st.tabs(['Trends', 'Drill-down', 'Experiment', 'Scenarios & forecast'])
with t1:
    d2 = d.assign(period=d.is_night.map({True:'night', False:'day'}))
    w = d2.groupby(['week','period']).agg(orders=('order_id','size'), gmv=('gmv','sum'), aov=('gmv','mean'),
                                          margin_per_order=('contribution','mean'), on_time=('on_time','mean')).reset_index()
    w['on_time'] *= 100
    cols = st.columns(2)
    for i, m in enumerate(['orders','gmv','aov','margin_per_order','on_time']):
        cols[i % 2].plotly_chart(px.line(w, x='week', y=m, color='period', markers=True, title=m.replace('_',' ')), width="stretch")
    b = d.groupby(['city','hour_band']).contribution.mean().reset_index()
    cols[1].plotly_chart(px.bar(b, x='hour_band', y='contribution', color='city', barmode='group', title='Margin per order by hour band',
                                category_orders={'hour_band':BANDS}), width="stretch")
with t2:
    st.subheader('City'); st.dataframe(table('city').style.format(FMT), hide_index=True, width="stretch")
    city = st.selectbox('Drill into city', sorted(d.city.unique())); d_all = d; d = d[d.city == city]
    st.subheader('Stores'); st.dataframe(table('store_id').style.format(FMT), hide_index=True, width="stretch")
    store = st.selectbox('Drill into store', sorted(d.store_id.unique())); d = d[d.store_id == store]
    st.subheader('Hours'); st.dataframe(table('hour').style.format(FMT), hide_index=True, width="stretch")
    hour = st.selectbox('Drill into hour (IST)', sorted(d.hour.unique()))
    st.subheader('Orders (latest 500)'); st.dataframe(d[d.hour == hour].tail(500), hide_index=True, width="stretch")
    d = d_all
with t3:
    st.info('Full-population results since launch. Sidebar filters do not apply to this tab.')
    eff = pd.read_csv(OUT/'exp_effects.csv'); wk = pd.read_csv(OUT/'exp_weekly.csv')
    fig = px.line(wk, x='week', y='lift_pct', markers=True, title='Lift in night orders per user, free vs control (95% CI)',
                  error_y=wk.lift_hi-wk.lift_pct, error_y_minus=wk.lift_pct-wk.lift_lo)
    st.plotly_chart(fig, width="stretch")
    st.dataframe(eff, hide_index=True, width="stretch")
    st.subheader('Randomisation balance'); st.dataframe(pd.read_csv(OUT/'exp_balance.csv'), hide_index=True)
with t4:
    st.info('Full-population results. Sidebar filters do not apply to this tab.')
    st.subheader('If everyone paid the ₹25 night fee (8 weeks, ₹)')
    st.caption('2-store columns are assumptions, not observed behaviour.')
    st.dataframe(pd.read_csv(OUT/'scenarios.csv').round(1), hide_index=True, width="stretch")
    f = pd.read_csv(OUT/'forecast.csv'); a = pd.read_csv(OUT/'forecast_accuracy.csv').iloc[0]
    st.subheader('4-week night demand forecast'); st.caption(f'14-day holdout error (MAPE): {a.mape:.1f}% vs {a.naive_mape:.1f}% for repeating last week.')
    st.plotly_chart(px.line(f, x='date', y='forecast', color='city'), width="stretch")
