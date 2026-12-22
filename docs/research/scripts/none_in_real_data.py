"""Fill step from one listed project, run on the data file it publishes.

Run from the repository root, once per pandas version:
    uv run --no-project --python 3.11 --with pandas==1.5.3 --with numpy==1.26.4 python docs/research/scripts/none_in_real_data.py
    uv run --no-project --python 3.11 --with pandas==2.0.3 --with numpy==1.26.4 python docs/research/scripts/none_in_real_data.py
"""

import pandas as pd

base = "https://raw.githubusercontent.com/bharani303/durga_project/511029d9a5b79293f38c0480d405d681765e573c/ML_Model/data_set/"
col = pd.concat([pd.read_csv(base + name) for name in ("train.csv", "test.csv")])["MasVnrType"]
print(pd.__version__, col.fillna(col.mode()[0]).value_counts().to_dict())
