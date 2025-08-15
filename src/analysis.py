"""
Natural History Museum — Ticketing Flow A/B Test Analysis.

Cleaned, scriptable version of the Colab notebook in
``notebooks/natural_history_museum_ticketing_flow_analysis.ipynb``.

Evaluates 5 A/B test variants of the donation prompt on the museum's online
ticketing flow and reports donation rate, average revenue, and pairwise
statistical significance.

Usage
-----
    python src/analysis.py --input data/data_analyst_task_ab_test_data.xlsx
"""

from __future__ import annotations

import argparse
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.stats import chisquare
from statsmodels.stats.proportion import proportions_ztest

warnings.filterwarnings("ignore")


# ---------------------------------------------------------------------------
# Data loading & cleaning
# ---------------------------------------------------------------------------

SHEET_NAME = "data_analyst_task_ab_test_data"


def load_data(path: Path) -> pd.DataFrame:
    """Load the A/B test export from the provided Excel file."""
    df = pd.read_excel(path, sheet_name=SHEET_NAME, engine="openpyxl")
    print(f"Loaded {len(df):,} rows from {path}")
    return df


def is_donation(sku: object) -> bool:
    """Return True if the SKU represents a donation product line.

    Donation SKUs follow one of these patterns:
      - GAAD-... or GACH-... with a numeric suffix (general admission add-on)
      - contains '-WD-' (exhibition donation marker)
      - contains 'DON' (standalone checkout donation)
    """
    if not isinstance(sku, str):
        return False
    if "GAAD" in sku and any(c.isdigit() for c in sku.split("-")[-1]):
        return True
    if "GACH" in sku and any(c.isdigit() for c in sku.split("-")[-1]):
        return True
    if "-WD-" in sku:
        return True
    if "DON" in sku:
        return True
    return False


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add donation, exhibition, general-admission flags and a parsed date."""
    df = df.copy()
    df["is_donation"] = df["Product SKU (evar45)"].apply(is_donation)
    df["is_exhibition"] = df["Product SKU (evar45)"].str.contains("-WD-|-ND-", na=False)
    df["is_general_admission"] = df["Product SKU (evar45)"].str.contains(
        "GAAD|GACH", na=False
    )
    df["date"] = pd.to_datetime(df["Date"]).dt.date
    return df


def aggregate_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Roll product-line rows up to one row per transaction."""
    transaction_df = (
        df.groupby("Transaction ID (evar77)")
        .agg(
            {
                "Target Activity > Experience": "first",
                "Revenue": "sum",
                "is_donation": "max",
                "is_exhibition": "max",
                "is_general_admission": "max",
                "Mobile Device Type": "first",
                "Languages": "first",
            }
        )
        .reset_index()
        .rename(
            columns={
                "Target Activity > Experience": "experience",
                "Revenue": "transaction_revenue",
                "Mobile Device Type": "device_type",
                "Languages": "language",
            }
        )
    )
    return transaction_df


# ---------------------------------------------------------------------------
# A/B test summary
# ---------------------------------------------------------------------------


def ab_test_summary(transaction_df: pd.DataFrame) -> pd.DataFrame:
    """Per-variant donation rate, transaction counts, and revenue summary."""
    summary = (
        transaction_df.groupby("experience")
        .agg(
            {
                "transaction_revenue": ["count", "mean", "median", "sum"],
                "is_donation": "mean",
            }
        )
        .reset_index()
    )
    summary.columns = [
        "experience",
        "num_transactions",
        "avg_revenue",
        "median_revenue",
        "total_revenue",
        "donation_rate",
    ]
    summary["pct_transactions"] = (
        summary["num_transactions"] / summary["num_transactions"].sum() * 100
    )
    return summary.sort_values("donation_rate", ascending=False)


# ---------------------------------------------------------------------------
# Statistical tests
# ---------------------------------------------------------------------------


def pairwise_donation_pvalues(transaction_df: pd.DataFrame) -> pd.DataFrame:
    """Pairwise two-proportion z-test p-values across all variants."""
    variants = transaction_df["experience"].unique()
    counts = []
    for variant in variants:
        sub = transaction_df[transaction_df["experience"] == variant]
        counts.append((variant, sub["is_donation"].sum(), len(sub)))

    names = [c[0] for c in counts]
    p_matrix = pd.DataFrame(index=names, columns=names, dtype=float)
    np.fill_diagonal(p_matrix.values, 1.0)

    for i in range(len(counts)):
        for j in range(i + 1, len(counts)):
            v1, c1, n1 = counts[i]
            v2, c2, n2 = counts[j]
            _, p = proportions_ztest([c1, c2], [n1, n2])
            p_matrix.loc[v1, v2] = p
            p_matrix.loc[v2, v1] = p
    return p_matrix


def distribution_fairness(transaction_df: pd.DataFrame) -> tuple[pd.Series, float]:
    """Chi-squared test on variant traffic share (excluding the disabled C)."""
    dist = transaction_df["experience"].value_counts(normalize=True) * 100
    c_label = next(
        (v for v in dist.index if "Yes Please" in v or v.startswith("C")), None
    )
    test_input = dist.drop(c_label) if c_label else dist
    result = chisquare(test_input)
    return dist, float(result.pvalue)


# ---------------------------------------------------------------------------
# Plotting
# ---------------------------------------------------------------------------


def plot_donation_rate(summary: pd.DataFrame, out_dir: Path | None = None) -> None:
    plt.figure(figsize=(12, 6))
    sns.barplot(x="experience", y="donation_rate", data=summary, palette="viridis")
    plt.ylim(0, 0.14)
    plt.title("Donation Rate by AB Test Variant")
    plt.xticks(rotation=45, ha="right")
    plt.ylabel("Donation Rate")
    plt.xlabel("Experience Variant")
    plt.tight_layout()
    if out_dir:
        plt.savefig(out_dir / "donation_rate.png", dpi=150)
    plt.show()


def plot_avg_revenue(summary: pd.DataFrame, out_dir: Path | None = None) -> None:
    plt.figure(figsize=(12, 6))
    sns.barplot(x="experience", y="avg_revenue", data=summary, palette="viridis")
    plt.ylim(0, 4.5)
    plt.title("Average Revenue by AB Test Variant")
    plt.xticks(rotation=45, ha="right")
    plt.ylabel("Average Revenue (£)")
    plt.xlabel("Experience Variant")
    plt.tight_layout()
    if out_dir:
        plt.savefig(out_dir / "avg_revenue.png", dpi=150)
    plt.show()


def plot_pvalue_heatmap(p_matrix: pd.DataFrame, out_dir: Path | None = None) -> None:
    plt.figure(figsize=(10, 8))
    mask = np.triu(np.ones_like(p_matrix, dtype=bool))
    sns.heatmap(
        p_matrix,
        annot=True,
        fmt=".3f",
        cmap="RdYlGn_r",
        vmin=0,
        vmax=0.1,
        mask=mask,
        linewidths=0.5,
        cbar_kws={"label": "p-value"},
    )
    plt.title("Statistical Significance Matrix of Donation Rates\n(Proportion Z-Test)", pad=20)
    plt.xticks(rotation=45, ha="right")
    plt.yticks(rotation=0)
    plt.tight_layout()
    if out_dir:
        plt.savefig(out_dir / "pvalue_heatmap.png", dpi=150)
    plt.show()


def plot_daily_volume(df: pd.DataFrame, out_dir: Path | None = None) -> None:
    daily_counts = (
        df.groupby(["date", "Target Activity > Experience"]).size().unstack(fill_value=0)
    )
    plt.figure(figsize=(14, 7))
    daily_counts.plot(kind="line", marker="o", alpha=0.8, ax=plt.gca())
    plt.title("Daily Transactions by AB Test Variant", fontsize=16)
    plt.ylabel("Number of Transactions")
    plt.xlabel("Date")
    plt.legend(title="Variant", bbox_to_anchor=(1.05, 1), loc="upper left")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    if out_dir:
        plt.savefig(out_dir / "daily_volume.png", dpi=150)
    plt.show()


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------


def run(input_path: Path, output_dir: Path | None = None) -> None:
    """Run the full analysis pipeline end-to-end."""
    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)

    df = load_data(input_path)
    df = engineer_features(df)
    transaction_df = aggregate_transactions(df)

    summary = ab_test_summary(transaction_df)
    print("\n=== A/B Test Summary ===")
    print(summary.to_string(index=False))

    p_matrix = pairwise_donation_pvalues(transaction_df)
    print("\n=== Pairwise Donation-Rate p-values ===")
    print(p_matrix.round(4).to_string())

    dist, chi_p = distribution_fairness(transaction_df)
    print("\n=== Variant Traffic Share (%) ===")
    print(dist.round(2).to_string())
    print(f"Chi-squared p-value (excluding Variant C): {chi_p:.3f}")

    plot_donation_rate(summary, output_dir)
    plot_avg_revenue(summary, output_dir)
    plot_pvalue_heatmap(p_matrix, output_dir)
    plot_daily_volume(df, output_dir)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/data_analyst_task_ab_test_data.xlsx"),
        help="Path to the A/B test Excel file.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional directory to save plots into.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run(args.input, args.output_dir)
