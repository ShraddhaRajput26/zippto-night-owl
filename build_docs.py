import markdown, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from weasyprint import HTML
from pathlib import Path
R = Path(__file__).parent; D = R/'docs'; O = R/'outputs'
def save(n): plt.tight_layout(); plt.savefig(D/n, dpi=160); plt.close()
h = pd.read_csv(O/'by_hourband_city.csv'); h.pivot(index='hour_band', columns='city', values='contribution').plot.bar(figsize=(8,3.2), rot=0)
plt.axhline(0, color='black', lw=.8); plt.ylabel('₹ per order'); plt.xlabel(''); plt.title('Contribution per order by hour band (IST)'); plt.legend(ncol=4, fontsize=8, loc='lower right'); save('hourband.png')
w = pd.read_csv(O/'exp_weekly.csv'); plt.figure(figsize=(8,3))
plt.errorbar(w.week_no, w.lift_pct, yerr=[w.lift_pct-w.lift_lo, w.lift_hi-w.lift_pct], marker='o', capsize=3)
plt.axhline(0, color='black', lw=.8); plt.xlabel('Week since launch'); plt.ylabel('Lift %'); plt.title('Free-delivery lift in night orders (95% CI)'); save('novelty.png')
f = pd.read_csv(O/'forecast.csv', parse_dates=['date']); f.pivot(index='date', columns='city', values='forecast').plot(figsize=(8,2.8))
plt.ylabel('Night orders'); plt.xlabel(''); plt.legend(ncol=4, fontsize=8); save('forecast.png')
CSS = '''<style>@page{size:A4;margin:16mm;@bottom-center{content:counter(page);font-size:8pt}}
body{font-family:'DejaVu Sans';font-size:%spt;line-height:1.4}h1{font-size:16pt}h2{font-size:12pt;margin:12px 0 6px}
table{border-collapse:collapse;width:100%%;margin:6px 0}td,th{border:1px solid #999;padding:3px 6px;text-align:left}th{background:#eee}
img{width:100%%}pre{font-size:7.5pt;background:#f5f5f5;padding:6px;white-space:pre-wrap}</style>'''
for name, size in [('report', 9.5), ('cfo_memo', 10)]:
    body = markdown.markdown((D/f'{name}.md').read_text(), extensions=['tables','fenced_code'])
    doc = HTML(string=CSS % size + body, base_url=str(D)).render(); doc.write_pdf(D/f'{name}.pdf'); print(name, len(doc.pages), 'pages')
