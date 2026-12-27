"""Bonus: 4-week night demand forecast by city (weekday pattern + recent level), with holdout backtest."""
import numpy as np, pandas as pd
from pathlib import Path
ROOT = Path(__file__).parent; OUT = ROOT/'outputs'
o = pd.read_parquet(ROOT/'data/orders_clean.parquet')
n = o[o.since_launch & o.is_night]
s = n.groupby([n.ts_ist.dt.normalize(),'city']).size().unstack().asfreq('D', fill_value=0)
def fc(train, h):
    last = train.tail(28); dow = last.groupby(last.index.dayofweek).mean()/last.mean(); level = train.tail(14).mean()
    idx = pd.date_range(train.index[-1]+pd.Timedelta('1D'), periods=h)
    return pd.DataFrame(dow.loc[idx.dayofweek].values*level.values, index=idx, columns=train.columns)
train, test = s.iloc[:-14], s.iloc[-14:]
pred = fc(train, 14)
mape = float((np.abs(pred.values-test.values)/test.values).mean()*100)
naive = np.tile(train.tail(7).values, (2,1)); mape_naive = float((np.abs(naive-test.values)/test.values).mean()*100)
f = fc(s, 28)
resid = (test-pred).values.std(axis=0)
out = f.stack().rename('forecast').reset_index(); out.columns = ['date','city','forecast']
sd = dict(zip(s.columns, resid)); out['low'] = out.forecast-1.96*out.city.map(sd); out['high'] = out.forecast+1.96*out.city.map(sd)
out.to_csv(OUT/'forecast.csv', index=False)
pd.DataFrame([dict(mape=mape, naive_mape=mape_naive, next_28_days=f.values.sum(), last_28_days=s.tail(28).values.sum())]).to_csv(OUT/'forecast_accuracy.csv', index=False)
print(mape, mape_naive, f.values.sum(), s.tail(28).values.sum(), f.mean().round(1).to_dict())
