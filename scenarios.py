"""What if every customer paid the INR 25 night fee? Uses control-arm behaviour, per city, per 8 weeks."""
import pandas as pd
from pathlib import Path
ROOT = Path(__file__).parent
o = pd.read_parquet(ROOT/'data/orders_clean.parquet'); e = pd.read_parquet(ROOT/'data/experiment.parquet')
share = len(e)/(e.experiment_group=='control').sum()
n = o[o.since_launch & o.is_night]; rows = []
for city, g in n[n.experiment_group=='control'].groupby('city'):
    m = (g.contribution+g.store_cost).mean(); N = len(g)*share; store = 4*56*2300
    now = n[n.city==city].contribution.sum()
    rows.append(dict(city=city, actual_8wk_inr=now, margin_before_store=m, orders_per_store_night=N/224,
        breakeven_orders_per_store_night=2300/m, all_pay_4_stores_inr=N*m-store,
        all_pay_2_stores_keep_all_orders_inr=N*m-store/2, all_pay_2_stores_keep_80pct_inr=0.8*N*m-store/2))
df = pd.DataFrame(rows); df.to_csv(ROOT/'outputs/scenarios.csv', index=False)
print(df.round(1).to_string(index=False)); print(df.sum(numeric_only=True).round(0))
