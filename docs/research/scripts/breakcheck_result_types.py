import sys, numpy as np, pandas as pd, sklearn
from importlib.metadata import version
from breakcheck.adapters.python.normalization import normalize_outcome
from sklearn.cluster import KMeans
print("python", sys.version.split()[0], {p: version(p) for p in ("breakcheck","numpy","pandas","scikit-learn")})
cases = {
 "python float": 1.5, "python float NaN": float("nan"), "list of float": [1.0, 2.0],
 "np.float64": np.float64(1.5), "np.float32": np.float32(1.5), "np.int64": np.int64(3), "np.bool_": np.bool_(True),
 "np.ndarray": np.array([1, 2]), "np.dtype": np.dtype("float32"),
 "pd.Series": pd.Series([1]), "pd.DataFrame": pd.DataFrame({"a": [1]}), "pd.Timestamp": pd.Timestamp("2026-01-01"),
 "sklearn estimator": KMeans(2),
}
for n, v in cases.items():
    try: normalize_outcome({"kind": "value", "payload": v}); r = "accepted"
    except Exception as e: r = f"REFUSED {type(e).__name__}: {e}"
    print(f"{n:20} {r}")
