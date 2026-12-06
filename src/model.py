"""Market-capacity model: how many branded coffee stores should each local authority support?

1. Baseline: national stores-per-resident rate x population.
2. Poisson regression on demand drivers (population, age mix, jobs, food-outlet density, region).
3. Improved: gradient boosting with a Poisson loss on the same features.
All models are scored with out-of-fold predictions from repeated 5-fold cross-validation,
so every local authority is predicted by a model that never saw it.
Whitespace = predicted capacity - current stores.

Run:  python src/model.py   (after fetch_data.py and build_dataset.py)
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import mean_absolute_error, mean_poisson_deviance, r2_score
from sklearn.model_selection import KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
PROC, REP, FIG = ROOT / "data" / "processed", ROOT / "reports", ROOT / "reports" / "figures"
SEED, REPEATS = 42, 5
NUMERIC = ["log_population", "share_18_24", "share_25_49", "share_65_plus",
           "log_jobs_per_resident", "log_food_outlets_per_1k"]
CATEGORICAL = ["region"]
TARGET = "n_branded"

# Chart style: reference palette (categorical slots in fixed order), recessive axes.
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlecolor": INK,
                     "axes.titleweight": "bold", "figure.dpi": 150, "axes.axisbelow": True})


def make_models():
    pre = ColumnTransformer([("num", StandardScaler(), NUMERIC),
                             ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL)])
    pre_tree = ColumnTransformer([("num", "passthrough", NUMERIC),
                                  ("cat", OneHotEncoder(handle_unknown="ignore",
                                                        sparse_output=False), CATEGORICAL)])
    return {
        "Poisson regression": make_pipeline(pre, PoissonRegressor(alpha=0.01, max_iter=1000)),
        "Gradient boosting (Poisson)": make_pipeline(pre_tree, HistGradientBoostingRegressor(
            loss="poisson", max_iter=300, learning_rate=0.05, max_leaf_nodes=15,
            min_samples_leaf=10, l2_regularization=1.0, random_state=SEED)),
    }


def oof_predictions(df):
    X, y = df[NUMERIC + CATEGORICAL], df[TARGET].to_numpy()
    preds = {"Baseline (per-capita rate)": np.zeros(len(df))}
    preds.update({name: np.zeros(len(df)) for name in make_models()})
    for r in range(REPEATS):
        for tr, te in KFold(5, shuffle=True, random_state=SEED + r).split(X):
            rate = y[tr].sum() / df.population.iloc[tr].sum()
            preds["Baseline (per-capita rate)"][te] += rate * df.population.iloc[te] / REPEATS
            for name, model in make_models().items():
                model.fit(X.iloc[tr], y[tr])
                preds[name][te] += model.predict(X.iloc[te]) / REPEATS
    return preds


def evaluate(y, preds):
    rows = []
    for name, p in preds.items():
        p = np.clip(p, 1e-6, None)
        rows.append({"model": name, "MAE (stores)": mean_absolute_error(y, p),
                     "R2": r2_score(y, p), "Poisson deviance": mean_poisson_deviance(y, p)})
    return pd.DataFrame(rows).round(3)


def chart_actual_vs_predicted(df, pred, path):
    fig, ax = plt.subplots(figsize=(6.4, 5))
    ax.scatter(pred, df[TARGET], s=22, color=SERIES[0], alpha=0.75, edgecolor="white", lw=0.8)
    hi = max(pred.max(), df[TARGET].max()) * 1.05
    ax.plot([0, hi], [0, hi], color=INK2, lw=1, ls="--")
    ax.text(hi * 0.97, hi * 0.9, "actual = predicted", color=INK2, ha="right", fontsize=9)
    ax.set_xlabel("Predicted branded coffee stores (out-of-fold)")
    ax.set_ylabel("Actual branded coffee stores")
    ax.set_title("Model capacity vs current estate, by local authority", loc="left")
    ax.grid(color=GRID, lw=0.6)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def chart_top_gaps(top, path):
    top = top.iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 4.6))
    ax.barh(top.la_name, top.starbucks_gap, color=SERIES[0], height=0.6)
    for yv, (v, a) in enumerate(zip(top.starbucks_gap, top.n_starbucks)):
        ax.text(v + 0.2, yv, f"+{v:.1f}  (now {a})", va="center", color=INK, fontsize=9)
    ax.set_xlabel("Additional Starbucks stores supported (modelled fair share minus current)")
    ax.set_title("Top 10 whitespace areas for Starbucks", loc="left")
    ax.set_xlim(0, top.starbucks_gap.max() * 1.35)
    ax.grid(axis="x", color=GRID, lw=0.6)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def chart_format_mix(stores, path):
    order = ["High street / other", "Retail park / mall", "Travel hub",
             "In-store concession", "Drive-thru"]
    mix = pd.crosstab(stores.brand, stores.format, normalize="index")[order] * 100
    mix = mix.loc[["Starbucks", "Costa", "Caffe Nero", "Pret"]].iloc[::-1]
    fig, ax = plt.subplots(figsize=(7.6, 3.6))
    left = np.zeros(len(mix))
    for i, fmt in enumerate(order):
        ax.barh(mix.index, mix[fmt], left=left, color=SERIES[i], height=0.6,
                edgecolor="white", lw=2, label=fmt)
        left += mix[fmt].to_numpy()
    ax.set_xlabel("Share of estate (%)")
    ax.set_xlim(0, 100)
    ax.set_title("Estate mix by location format", loc="left")
    ax.legend(ncol=3, fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.22))
    fig.tight_layout(); fig.savefig(path); plt.close(fig)
    return mix.iloc[::-1].round(1)


def chart_importance(model, df, path):
    X, y = df[NUMERIC + CATEGORICAL], df[TARGET]
    model.fit(X, y)
    imp = permutation_importance(model, X, y, n_repeats=20, random_state=SEED,
                                 scoring="neg_mean_absolute_error")
    s = pd.Series(imp.importances_mean, index=NUMERIC + CATEGORICAL).sort_values()
    labels = {"log_population": "Population", "share_18_24": "Share aged 18-24",
              "share_25_49": "Share aged 25-49", "share_65_plus": "Share aged 65+",
              "log_jobs_per_resident": "Jobs per resident (commuter inflow, log)",
              "log_food_outlets_per_1k": "Other food outlets per 1k residents (log)",
              "region": "Region"}
    fig, ax = plt.subplots(figsize=(7, 3.8))
    ax.barh([labels[i] for i in s.index], s.values, color=SERIES[0], height=0.6)
    ax.set_xlabel("Increase in MAE when the feature is shuffled (stores)")
    ax.set_title("What drives coffee-store capacity", loc="left")
    ax.grid(axis="x", color=GRID, lw=0.6)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)
    return s.sort_values(ascending=False).rename(index=labels).round(2)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(PROC / "local_authorities.csv")
    stores = pd.read_csv(PROC / "stores.csv")
    # Both ratios are heavily skewed (City of London has ~60 jobs per resident): log them.
    df["log_jobs_per_resident"] = np.log(df.jobs_per_resident)
    df["log_food_outlets_per_1k"] = np.log1p(df.other_food_outlets_per_1k)
    y = df[TARGET].to_numpy()

    preds = oof_predictions(df)
    scores = evaluate(y, preds)
    best = scores.sort_values("Poisson deviance").iloc[0].model
    df["predicted_capacity"] = preds[best]
    df["whitespace"] = df.predicted_capacity - df[TARGET]

    # Starbucks fair share: its national share of the branded estate applied to modelled capacity.
    sb_share = df.n_starbucks.sum() / df[TARGET].sum()
    df["starbucks_fair_share"] = df.predicted_capacity * sb_share
    df["starbucks_gap"] = df.starbucks_fair_share - df.n_starbucks
    cols = ["la_name", "region", "population", "n_branded", "predicted_capacity",
            "n_starbucks", "n_costa", "starbucks_gap"]
    top = df.sort_values("starbucks_gap", ascending=False).head(10)[cols]
    over = df.sort_values("whitespace").head(5)[["la_name", "n_branded", "predicted_capacity",
                                                 "whitespace"]]

    chart_actual_vs_predicted(df, df.predicted_capacity, FIG / "actual_vs_predicted.png")
    chart_top_gaps(top, FIG / "starbucks_whitespace_top10.png")
    mix = chart_format_mix(stores, FIG / "format_mix.png")
    importance = chart_importance(make_models()[best], df, FIG / "drivers.png")

    df.to_csv(PROC / "local_authorities_scored.csv", index=False)
    fmt = lambda d: d.to_markdown(index=False, floatfmt=".2f")
    (REP / "results.md").write_text("\n\n".join([
        "# Results",
        f"Local authorities: {len(df)} (Great Britain). Branded stores: {int(y.sum())}. "
        f"Starbucks share of branded estate: {sb_share:.1%}.",
        "## Model comparison (out-of-fold, 5-fold CV x 5 repeats)", fmt(scores),
        f"Selected model: **{best}**",
        "## Top 10 Starbucks whitespace areas", fmt(top.round(2)),
        "## Most saturated areas (current stores above modelled capacity)", fmt(over.round(2)),
        "## Estate mix by format (% of each brand's stores)", mix.to_markdown(floatfmt=".1f"),
        "## Capacity drivers (permutation importance, MAE increase)",
        importance.to_frame("MAE increase").to_markdown(floatfmt=".2f"),
    ]) + "\n")
    print(scores.to_string(index=False)); print("best:", best)
    print(top.round(2).to_string(index=False)); print(mix); print(importance)


if __name__ == "__main__":
    main()
