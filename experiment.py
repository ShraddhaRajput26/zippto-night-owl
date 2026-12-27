"""Free delivery vs control. Run after run.py."""
import duckdb, numpy as np, pandas as pd
from scipy import stats
from pathlib import Path
ROOT = Path(__file__).parent; OUT = ROOT/'outputs'
o = pd.read_parquet(ROOT/'data/orders_clean.parquet'); e = pd.read_parquet(ROOT/'data/experiment.parquet')
c = pd.read_csv(ROOT/'data/raw/customers.csv')
u = e[['customer_id','experiment_group']].merge(c, on='customer_id', how='left').set_index('customer_id')
def add(df, **aggs):
    g = df.groupby('customer_id').agg(**aggs); return u.join(g).fillna({k: 0 for k in aggs})
pre, post = o[~o.since_launch], o[o.since_launch]; night, day = post[post.is_night], post[~post.is_night]
post = post.assign(var_cm=post.contribution+post.store_cost)
night = post[post.is_night]; day = post[~post.is_night]
u = add(pre, pre_orders=('order_id','size'), pre_gmv=('gmv','sum'))
u = add(night, night_orders=('order_id','size'), night_gmv=('gmv','sum'), night_var_cm=('var_cm','sum'), night_cm=('contribution','sum'), night_refund=('refund','sum'))
u = add(day, day_orders=('order_id','size'), day_var_cm=('var_cm','sum'))
u = add(post, orders=('order_id','size'), total_var_cm=('var_cm','sum'), total_cm=('contribution','sum'))
u['night_converted'] = (u.night_orders > 0).astype(float)
u['pre_active'] = (u.pre_orders > 0).astype(float)
u['tenure_days'] = (pd.Timestamp('2026-09-28') - pd.to_datetime(u.signup_date)).dt.days
T = u.experiment_group == "free_delivery"; C = ~T  # treatment / control masks

n = [T.sum(), C.sum()]
srm_p = stats.chisquare(n).pvalue
bal = []
for m in ['pre_orders','pre_gmv','pre_active','tenure_days']:
    a, b = u.loc[T, m], u.loc[C, m]
    bal.append((m, a.mean(), b.mean(), (a.mean()-b.mean())/np.sqrt((a.var()+b.var())/2), stats.ttest_ind(a, b, equal_var=False).pvalue))
for city in sorted(u.city.unique()):
    a, b = (u.loc[T,'city']==city).astype(float), (u.loc[C,'city']==city).astype(float)
    bal.append((f'city={city}', a.mean(), b.mean(), (a.mean()-b.mean())/np.sqrt((a.var()+b.var())/2), stats.ttest_ind(a, b, equal_var=False).pvalue))
bal = pd.DataFrame(bal, columns=['metric','free','control','std_diff','p'])

def mean_diff(name, a, b):
    d = a.mean()-b.mean(); se = np.sqrt(a.var()/len(a)+b.var()/len(b))
    return dict(metric=name, free=a.mean(), control=b.mean(), diff=d, ci_low=d-1.96*se, ci_high=d+1.96*se,
                lift_pct=100*d/abs(b.mean()), p=2*stats.norm.sf(abs(d/se)))
def ratio_diff(name, num, den):
    """Per-order metric, delta-method SE (users are the randomisation unit)."""
    r = []
    for mask in (T, C):
        x, y = u.loc[mask, num], u.loc[mask, den]; R = x.mean()/y.mean()
        r.append((R, (x-R*y).var()/(len(x)*y.mean()**2)))
    d = r[0][0]-r[1][0]; se = np.sqrt(r[0][1]+r[1][1])
    return dict(metric=name, free=r[0][0], control=r[1][0], diff=d, ci_low=d-1.96*se, ci_high=d+1.96*se,
                lift_pct=100*d/abs(r[1][0]), p=2*stats.norm.sf(abs(d/se)))
eff = [mean_diff(label, u.loc[T,m], u.loc[C,m]) for label, m in [
    ('night conversion (share of users)','night_converted'), ('night orders per user','night_orders'),
    ('day orders per user','day_orders'), ('all orders per user','orders'),
    ('night contribution per user, before store cost','night_var_cm'), ('night contribution per user, fully loaded','night_cm'),
    ('total contribution per user, before store cost','total_var_cm'), ('total contribution per user, fully loaded','total_cm')]]
eff += [ratio_diff('night AOV','night_gmv','night_orders'), ratio_diff('night contribution per order, before store cost','night_var_cm','night_orders'),
        ratio_diff('night contribution per order, fully loaded','night_cm','night_orders'), ratio_diff('night refunded INR per order','night_refund','night_orders')]
# CUPED: remove variance explained by pre-launch ordering
for m in ['night_orders','orders','total_var_cm']:
    th = np.cov(u[m], u.pre_orders)[0,1]/u.pre_orders.var(); adj = u[m]-th*(u.pre_orders-u.pre_orders.mean())
    eff.append(mean_diff(f'CUPED {m}', adj[T], adj[C]))
eff = pd.DataFrame(eff)

weekly = []
for w, g in night.groupby('week'):
    k = g.groupby('customer_id').size().reindex(u.index, fill_value=0)
    r = mean_diff(str(w)[:10], k[T], k[C]); r['week_no'] = len(weekly)+1
    r['lift_lo'], r['lift_hi'] = 100*r['ci_low']/r['control'], 100*r['ci_high']/r['control']; weekly.append(r)
weekly = pd.DataFrame(weekly).rename(columns={'metric':'week'})
fit = stats.linregress(weekly.week_no, weekly.lift_pct)

# per-city heterogeneity
city = []
for name in sorted(u.city.unique()):
    m = u.city==name; r = mean_diff(name, u.loc[T&m,'night_orders'], u.loc[C&m,'night_orders']); city.append(r)
city = pd.DataFrame(city)

for name, df in [('exp_balance',bal),('exp_effects',eff),('exp_weekly',weekly),('exp_city',city)]:
    df.to_csv(OUT/f'{name}.csv', index=False); print('\n', name); print(df.round(4).to_string(index=False))
print('n', n, 'SRM p', srm_p, 'novelty slope pct/week', fit.slope, '+/-', 1.96*fit.stderr, 'p', fit.pvalue)

# Bonus: do night users order more in the day too?
ad = u.night_converted == 1; rows = []
for label, m in [('used night delivery', ad), ('did not', ~ad)]:
    rows.append(dict(cohort=label, users=int(m.sum()), day_per_user_pre=u.loc[m,'pre_orders'].mean(), day_per_user_post=u.loc[m,'day_orders'].mean()))
did = pd.DataFrame(rows); did['change'] = did.day_per_user_post-did.day_per_user_pre
did.to_csv(OUT/'habit_did.csv', index=False); print(did.round(3).to_string(index=False))

# Robustness: regression adjustment for the small pre-period imbalance (activity, tenure)
import statsmodels.formula.api as smf
u['free'] = T.astype(int); rob = []
for m in ['night_orders','night_converted','day_orders','total_var_cm']:
    f = smf.ols(f'{m} ~ free + pre_orders + pre_active + tenure_days + city', data=u).fit(cov_type='HC3')
    rob.append(dict(metric=m, adjusted_diff=f.params.free, ci_low=f.conf_int().loc['free',0], ci_high=f.conf_int().loc['free',1], p=f.pvalues.free))
rob = pd.DataFrame(rob); rob.to_csv(OUT/'exp_robustness.csv', index=False); print(rob.round(4).to_string(index=False))
