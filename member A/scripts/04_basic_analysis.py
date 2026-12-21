from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "processed" / "excess_returns.csv"
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "reports" / "figures"

required = [
    "port_ret",
    "port_ret_net",
    "bench_ret",
    "excess_ret",
    "excess_ret_net",
]

d = pd.read_csv(INPUT)

expected_months = pd.period_range("2017-01", "2026-10", freq="M").astype(str).tolist()
assert len(d) == 118
assert d["month"].is_unique
assert d["month"].tolist() == expected_months
assert not d[required].isna().any().any()
assert np.allclose(d["excess_ret"], d["port_ret"] - d["bench_ret"])
assert np.allclose(
    d["excess_ret_net"],
    d["port_ret_net"] - d["bench_ret"],
)

y = d["excess_ret_net"].to_numpy()
y_gross = d["excess_ret"].to_numpy()
y_centered = y - y.mean()
y_squared = y_centered**2

PROCESSED.mkdir(parents=True, exist_ok=True)
FIGURES.mkdir(parents=True, exist_ok=True)

# Machine-readable analysis tables
pd.DataFrame(
    {
        "month": d["month"],
        "excess_ret_net": d["excess_ret_net"],
    }
).to_csv(
    PROCESSED / "excess_returns_for_analysis_net.csv",
    index=False,
    encoding="utf-8-sig",
)

pd.DataFrame(
    {
        "month": d["month"],
        "excess_ret": d["excess_ret"],
    }
).to_csv(
    PROCESSED / "excess_returns_for_analysis_gross.csv",
    index=False,
    encoding="utf-8-sig",
)

strategy_12m = (
    (1 + d["port_ret_net"])
    .rolling(window=12)
    .apply(np.prod, raw=True)
)
benchmark_12m = (
    (1 + d["bench_ret"])
    .rolling(window=12)
    .apply(np.prod, raw=True)
)
rolling_net = strategy_12m - benchmark_12m

rolling_df = pd.DataFrame(
    {
        "month": d["month"],
        "rolling_12m_excess_net": rolling_net,
    }
)
rolling_df.to_csv(
    PROCESSED / "rolling_12m_net.csv",
    index=False,
    encoding="utf-8-sig",
)
assert rolling_df["rolling_12m_excess_net"].notna().sum() == 107


def describe(x: np.ndarray) -> dict[str, float | int]:
    q1, median, q3 = np.quantile(x, [0.25, 0.5, 0.75])
    return {
        "n": int(len(x)),
        "mean": float(np.mean(x)),
        "sd": float(np.std(x, ddof=1)),
        "min": float(np.min(x)),
        "q1": float(q1),
        "median": float(median),
        "q3": float(q3),
        "max": float(np.max(x)),
        "skewness": float(stats.skew(x, bias=False)),
        "excess_kurtosis": float(stats.kurtosis(x, fisher=True, bias=False)),
    }


net_desc = describe(y)
gross_desc = describe(y_gross)

stats_table = pd.DataFrame(
    [
        ("n", net_desc["n"], gross_desc["n"]),
        ("mean", net_desc["mean"], gross_desc["mean"]),
        ("sd", net_desc["sd"], gross_desc["sd"]),
        ("min", net_desc["min"], gross_desc["min"]),
        ("q1", net_desc["q1"], gross_desc["q1"]),
        ("median", net_desc["median"], gross_desc["median"]),
        ("q3", net_desc["q3"], gross_desc["q3"]),
        ("max", net_desc["max"], gross_desc["max"]),
        ("skewness", net_desc["skewness"], gross_desc["skewness"]),
        (
            "excess_kurtosis",
            net_desc["excess_kurtosis"],
            gross_desc["excess_kurtosis"],
        ),
    ],
    columns=["metric", "excess_ret_net", "excess_ret"],
)
stats_table.to_csv(
    PROCESSED / "basic_descriptive_statistics.csv",
    index=False,
    encoding="utf-8-sig",
)


def acf_values(x: np.ndarray, max_lag: int = 12) -> np.ndarray:
    centered = x - np.mean(x)
    denom = float(np.dot(centered, centered))
    return np.array(
        [
            float(np.dot(centered[:-lag], centered[lag:]) / denom)
            for lag in range(1, max_lag + 1)
        ]
    )


acf_net = acf_values(y)
acf_squared = acf_values(y_squared)
band = 1.96 / math.sqrt(len(y))

acf_table = pd.DataFrame(
    {
        "lag": np.arange(1, 13),
        "acf_excess_ret_net": acf_net,
        "acf_centered_net_squared": acf_squared,
        "approx_95_bound": band,
    }
)
acf_table.to_csv(
    PROCESSED / "acf_excess_ret_net.csv",
    index=False,
    encoding="utf-8-sig",
)

lb_net = acorr_ljungbox(y, lags=[4, 8, 12], return_df=True)
lb_sq = acorr_ljungbox(y_squared, lags=[4, 8, 12], return_df=True)
arch_rows = []
for lag in (1, 4, 8, 12):
    statistic, p_value, _, _ = het_arch(y_centered, nlags=lag)
    arch_rows.append(("ARCH-LM", lag, float(statistic), float(p_value)))

diagnostic_rows = []
for lag in (4, 8, 12):
    diagnostic_rows.append(
        (
            "Ljung-Box(excess_ret_net)",
            lag,
            float(lb_net.loc[lag, "lb_stat"]),
            float(lb_net.loc[lag, "lb_pvalue"]),
        )
    )
for lag in (4, 8, 12):
    diagnostic_rows.append(
        (
            "Ljung-Box(centered_squared_net)",
            lag,
            float(lb_sq.loc[lag, "lb_stat"]),
            float(lb_sq.loc[lag, "lb_pvalue"]),
        )
    )
diagnostic_rows.extend(arch_rows)

diagnostics_df = pd.DataFrame(
    diagnostic_rows,
    columns=["test", "lag", "statistic", "p_value"],
)
diagnostics_df.to_csv(
    PROCESSED / "diagnostics_summary.csv",
    index=False,
    encoding="utf-8-sig",
)

data_dictionary = pd.DataFrame(
    [
        ("month", "月份，YYYY-MM", "时间索引", "118 个自然月连续"),
        ("port_ret", "策略扣费前月收益", "辅助分析", "小数；0.01 表示 1%"),
        ("port_ret_net", "策略扣费后月收益", "主分析计算", "已扣除佣金和印花税"),
        ("bench_ret", "历史沪深 300 成分等权基准毛月收益", "比较基准", "毛收益口径"),
        ("excess_ret", "策略毛收益减基准收益", "稳健性对照", "excess_ret=port_ret-bench_ret"),
        ("excess_ret_net", "策略扣费后收益减基准收益", "主分析变量", "excess_ret_net=port_ret_net-bench_ret"),
        ("index_ret", "沪深 300 价格指数月收益", "辅助基准", "权重结构与主基准不同"),
        ("n_hold", "月末正权重持仓数", "数据检查", "目标持仓 30 只"),
        ("turnover", "调仓半换手率", "数据检查", "无调仓月份为 0"),
    ],
    columns=["column", "description", "role", "note"],
)
data_dictionary.to_csv(
    PROCESSED / "data_dictionary.csv",
    index=False,
    encoding="utf-8-sig",
)

rolling_valid = rolling_net.dropna().to_numpy()
audit = {
    "rows": int(len(d)),
    "first_month": str(d["month"].iloc[0]),
    "last_month": str(d["month"].iloc[-1]),
    "calendar_complete": True,
    "missing_required": 0,
    "max_abs_gross_formula_error": float(
        np.max(np.abs(d["excess_ret"] - (d["port_ret"] - d["bench_ret"])))
    ),
    "max_abs_net_formula_error": float(
        np.max(
            np.abs(
                d["excess_ret_net"]
                - (d["port_ret_net"] - d["bench_ret"])
            )
        )
    ),
    "excess_ret_net": net_desc,
    "excess_ret": gross_desc,
    "rolling_12m_net": describe(rolling_valid),
    "rolling_12m_net_first_acf": float(acf_values(rolling_valid, max_lag=1)[0]),
    "ljung_box_excess_ret_net": {
        str(lag): {
            "statistic": float(lb_net.loc[lag, "lb_stat"]),
            "p_value": float(lb_net.loc[lag, "lb_pvalue"]),
        }
        for lag in (4, 8, 12)
    },
    "arch_lm": {
        str(row[1]): {"statistic": row[2], "p_value": row[3]}
        for row in arch_rows
    },
}
(PROCESSED / "data_audit_summary.json").write_text(
    json.dumps(audit, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

# Figures
plt.rcParams.update(
    {
        "font.family": "SimSun",
        "axes.unicode_minus": False,
        "figure.facecolor": "#F5F8F7",
        "axes.facecolor": "#FFFFFF",
        "axes.edgecolor": "#D8E4E1",
        "axes.labelcolor": "#36545C",
        "xtick.color": "#62757D",
        "ytick.color": "#62757D",
        "text.color": "#18333C",
        "grid.color": "#E7EEEC",
    }
)

dates = pd.to_datetime(d["month"] + "-01")
fig, ax = plt.subplots(figsize=(12.4, 5.8), dpi=180)
colors = np.where(y >= 0, "#0F766E", "#B65C3A")
ax.bar(dates, y * 100, width=24, color=colors, zorder=3)
ax.axhline(0, color="#18333C", linewidth=1.1)
ax.set_title("118 个月扣费后超额收益", pad=14, fontsize=18, fontweight="bold")
ax.set_ylabel("月度收益率（%）")
ax.grid(axis="y")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(FIGURES / "basic_monthly_excess_returns.png", bbox_inches="tight")
plt.close(fig)

fig, axes = plt.subplots(2, 1, figsize=(11.8, 7.8), dpi=180, sharex=True)
lags = np.arange(1, 13)
for ax, values, color, title in [
    (axes[0], acf_net, "#0F766E", "扣费后超额收益的 ACF"),
    (axes[1], acf_squared, "#C58A33", "中心化收益平方的 ACF"),
]:
    ax.axhspan(-band, band, color="#7A938D", alpha=0.14, label="近似 95% 带")
    ax.axhline(0, color="#18333C", linewidth=0.9)
    ax.vlines(lags, 0, values, color=color, linewidth=2.2)
    ax.scatter(lags, values, color=color, s=38, zorder=3)
    ax.set_title(title, loc="left", fontsize=14, fontweight="bold")
    ax.set_ylabel("自相关系数")
    ax.grid(axis="y")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper right")
axes[1].set_xlabel("滞后月数")
axes[1].set_xticks(lags)
fig.tight_layout()
fig.savefig(FIGURES / "basic_acf_diagnostics.png", bbox_inches="tight")
plt.close(fig)

fig, ax = plt.subplots(figsize=(12.4, 5.8), dpi=180)
valid_dates = dates[rolling_net.notna()]
ax.plot(
    valid_dates,
    rolling_valid * 100,
    color="#0F766E",
    linewidth=2.1,
    label="扣费后滚动超额收益",
)
ax.axhline(0, color="#18333C", linewidth=1.0)
ax.set_title("107 个重叠的 12 个月滚动超额收益", pad=14, fontsize=18, fontweight="bold")
ax.set_ylabel("滚动收益率（%）")
ax.grid(axis="y")
ax.legend(frameon=False, loc="upper right")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(FIGURES / "basic_rolling_12m_returns.png", bbox_inches="tight")
plt.close(fig)

print("Basic analysis completed.")
print(f"rows={len(d)}")
print(f"excess_ret_net_mean={net_desc['mean']:.12f}")
print(f"excess_ret_net_sd={net_desc['sd']:.12f}")
print(f"rolling_12m_net_n={len(rolling_valid)}")
