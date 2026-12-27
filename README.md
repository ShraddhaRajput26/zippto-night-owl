# Zippto Night Owl: are late-night orders making or losing money?

**Losing: -₹21.52 contribution per night order vs +₹97.17 by day.**

- Report: [docs/report.pdf](docs/report.pdf)
- CFO memo: [docs/cfo_memo.pdf](docs/cfo_memo.pdf)
- Answer table with queries: [outputs/answers.md](outputs/answers.md)
- Live dashboard: [ADD-STREAMLIT-LINK](https://zippto-night-owl-a2qgjn8myyhabz6acndnpi.streamlit.app/)

## Layout
| Path | Content |
|---|---|
| `sql/` | Cleaning, 12 questions, unit economics (DuckDB) |
| `run.py` | Rebuilds the clean data and answers |
| `experiment.py`, `scenarios.py`, `forecast.py` | Experiment readout, fee scenarios, demand forecast |
| `verify.py` | Separate pandas check of the 12 answers |
| `app.py` | Streamlit dashboard |

## Reproduce
Unzip the competition dataset into `data/raw/`, then:

```
pip install -r requirements.txt -r requirements-analysis.txt
python run.py && python experiment.py && python scenarios.py && python forecast.py && python verify.py
streamlit run app.py
```
