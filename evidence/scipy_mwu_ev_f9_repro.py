import csv
import io
from urllib.request import urlopen

import numpy as np
from scipy.stats import mannwhitneyu

url = ("https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/"
       "1dcc2bf5f955cc1224a3e1307256e1fe86b68dae/csv/nycflights13/flights.csv")
with urlopen(url) as response:
    rows = list(csv.DictReader(io.TextIOWrapper(response, encoding="utf-8")))
x, y = [np.array([float(r["distance"]) for r in rows
                  if r["carrier"] == c], dtype=np.float32)
        for c in ("EV", "F9")]
assert (x.size, y.size) == (54173, 685)
assert x.max() < y.min()  # Every pair contributes zero to U.
for a in (x, x[::-1].copy(), np.random.default_rng(20261206).permutation(x)):
    print(float(mannwhitneyu(a, y, method="asymptotic").statistic))
