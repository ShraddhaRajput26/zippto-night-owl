"""Independent pandas re-computation of the 12 answers from raw CSVs (no shared code with the SQL)."""
import pandas as pd
from pathlib import Path
R = Path(__file__).parent/'data/raw'
o = pd.read_csv(R/'orders.csv', keep_default_na=False, dtype={'created_at':str})
utc = o.source_system.eq('legacy_pos'); t = pd.to_datetime(o.created_at, format='mixed', utc=True).dt.tz_localize(None)
o['ts'] = t.where(~utc, t + pd.Timedelta(hours=5, minutes=30))
o['city'] = o.city.str.strip().str.lower().replace({'bangalore':'bengaluru','blr':'bengaluru','bombay':'mumbai','gurgaon':'gurugram','hyd':'hyderabad'}).str.title()
raw = len(o); d = o.drop_duplicates('order_id'); dups = raw-len(d); d = d[d.is_test.astype(str) != 'True']
ref = d[d.status=='REFUNDED']; ref = (-ref.set_index(ref.order_id.str[:-2]).gmv)
x = d[d.status=='DELIVERED'].copy(); x['refund'] = x.order_id.map(ref).fillna(0)
print('Q1', len(x))
p = x[x.ts >= '2026-09-28'].copy(); p['night'] = p.ts.dt.hour < 4
p['net'] = p.gmv-p.refund
print('Q2', p.groupby('city').net.sum().sort_values(ascending=False).round(2).to_dict())
print('Q3', round(100*p.night.mean(), 2))
print('Q4', p.groupby('night').gmv.mean().round(2).to_dict())
print('Q5', (100*p.delivered_minutes.astype(float).le(p.promised_minutes).groupby(p.night).mean()).round(2).to_dict())
rc = pd.read_csv(R/'cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
p['cm'] = .22*(p.gmv-p.discount)+p.delivery_fee-p.ts.dt.hour.map(rc)-7
s = pd.read_csv(R/'stores.csv'); ns = s[s.night_enabled]; nights = p.ts.dt.normalize().nunique()
tot = p.groupby('night').cm.sum(); tot[True] -= len(ns)*nights*2300
print('Q6', (tot/p.groupby('night').size()).round(2).to_dict())
n = p[p.night]; city = (n.groupby('city').cm.sum()-ns.groupby('city').size()*nights*2300)/n.groupby('city').size()
print('Q7', city.round(2).sort_values().to_dict())
k = n.groupby('customer_id').size(); print('Q8', round(100*(k>=2).mean(), 2))
g = p.groupby('night')[['refund','gmv']].sum(); print('Q9', (100*g.refund/g.gmv).round(3).to_dict())
print('Q10', dups); print('Q11', int(utc.sum()))
e = pd.read_csv(R/'experiment_assignment.csv'); per = e.customer_id.map(k).fillna(0).groupby(e.experiment_group).mean()
print('Q12', per.round(4).to_dict(), round(100*(per['free_delivery']/per['control']-1), 2))
