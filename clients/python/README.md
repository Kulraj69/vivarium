# rehoboam-data

Read Rehoboam's open data in one line: world mood, 36 live sources, trending searches and forecast ledgers. No key and no dependencies.

```sh
pip install "git+https://github.com/Kulraj69/vivarium#subdirectory=clients/python"
rehoboam-data summary
rehoboam-data rows hormuz --csv > hormuz.csv
```

```python
import rehoboam_data as rd
rd.mood()["overall"]           # emotion shares, strongest feeling, texts scored
rd.series("sofr")              # [{"t": "2026-12-30", "v": 4.2, "rev": 1}, ...]
rd.frame("mood_history")       # pandas DataFrame (pip install "rehoboam-data[pandas]")
```

Every endpoint, its update schedule and its format are listed in [docs/API.md](https://github.com/Kulraj69/vivarium/blob/main/docs/API.md).
