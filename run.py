"""Rebuild every number: python run.py  (needs data/raw/*.csv)"""
import re, json, duckdb, pandas as pd
from pathlib import Path
ROOT = Path(__file__).parent; RAW = ROOT/'data/raw'; OUT = ROOT/'outputs'; OUT.mkdir(exist_ok=True)
con = duckdb.connect()
for t, f in [('raw_orders','orders'),('stores','stores'),('experiment','experiment_assignment'),('customers','customers'),('cost_rider','cost_rider_by_hour')]:
    opt = ", all_varchar=true" if t in ('raw_orders','stores') else ""
    con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_csv('{RAW/(f+'.csv')}', header=true{opt})")
con.execute((ROOT/'sql/01_clean.sql').read_text())

parts = re.split(r'^-- (Q\d+)\n', (ROOT/'sql/02_questions.sql').read_text(), flags=re.M)[1:]
md = ['# Answer table\n']
for q, sql in zip(parts[::2], parts[1::2]):
    df = con.execute(sql).df()
    md.append(f"## {q}\n\n**Answer:** " + '; '.join(', '.join(f'{k} = {v}' for k, v in r.items()) for r in df.to_dict('records')) + f"\n\n```sql\n{sql.strip()}\n```\n")
    print(q, df.to_dict('records'))
(OUT/'answers.md').write_text('\n'.join(md))

for name, sql in re.findall(r'-- name: (\w+)\n(.*?)(?=-- name:|\Z)', (ROOT/'sql/03_unit_economics.sql').read_text(), flags=re.S):
    df = con.execute(sql).df(); df.to_csv(OUT/f'{name}.csv', index=False); print('\n', name); print(df.round(2).to_string(index=False))

q = lambda s: con.execute(s).fetchone()[0]
counts = dict(raw=q('select count(*) from stg'), after_dedup=q('select count(*) from dedup'), after_test=q('select count(*) from no_test'),
    refund_rows=q("select count(*) from no_test where status='REFUNDED'"), cancelled=q("select count(*) from no_test where status='CANCELLED'"),
    delivered=q('select count(*) from orders_clean'), utc=q('select count(*) from stg where was_utc'),
    test_rows=q('select count(*) from dedup where is_test'), city_rows=q('select count(*) from stg where city_raw<>city'),
    night_clock_flips=q("select count(*) from stg where was_utc and (hour(ts_ist)<4) <> (hour(ts_ist - interval 330 minute)<4)"),
    idle_store_nights=q("select count(*) from store_nights s where not exists (select 1 from orders_clean o where o.store_id=s.store_id and o.order_date=s.night_date and o.is_night)"),
    store_nights=q('select count(*) from store_nights'),
    prelaunch_night=q('select count(*) from orders_clean where is_night and not since_launch'))
(OUT/'cleaning_counts.json').write_text(json.dumps(counts, indent=1)); print(counts)
con.execute(f"""COPY (SELECT order_id, customer_id, store_id, city, ts_ist, hour, week, is_night, since_launch, experiment_group,
  gmv, discount, delivery_fee, net_revenue, rider_cost, packaging_cost, store_cost, contribution, refund, on_time
  FROM orders_clean ORDER BY ts_ist) TO '{ROOT/'data/orders_clean.parquet'}' (FORMAT parquet, COMPRESSION zstd)""")
con.execute(f"COPY experiment TO '{ROOT/'data/experiment.parquet'}' (FORMAT parquet)")
