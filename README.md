# Natural History Museum Ticketing Flow Analysis

> A/B test analysis of the Natural History Museum's online ticketing donation flow, evaluating five design variants to identify the configuration that maximises donation revenue.

---

## Project Overview

The Natural History Museum (NHM) ran a controlled A/B experiment on its online ticketing checkout flow to identify which donation prompt design best converts ticket buyers into donors and maximises donation revenue. This repository contains the end-to-end analysis: data preparation, transaction-level aggregation, statistical testing, segmentation by device and language, and the final recommendation deck.

The headline result: **Variant B ("I Want To Help" Radio Buttons) drives the highest revenue per transaction (£4.36) with a statistically significant +18.5% lift over the control**, and is recommended for site-wide rollout.

## Purpose of the Analysis

- Evaluate **5 A/B test variants** of the donation prompt in the museum's ticketing flow.
- Identify the variant that **maximises donation revenue per transaction** without harming overall ticket conversion.
- Validate **test integrity** (balanced traffic allocation, time-distribution fairness).
- Translate findings into **clear, actionable recommendations** for the digital product team.

## Dataset / Source Description

The analysis is based on a transaction-level export from the museum's analytics platform.

| Attribute | Detail |
|---|---|
| Source file | `data_analyst_task_ab_test_data.xlsx` |
| Test window | 28 May – 9 June 2025 (13 days) |
| Total transactions | 33,238 (excluding Variant C after 4 June) |
| Granularity | One row per product line; aggregated to transaction level for analysis |
| Key fields | `Transaction ID (evar77)`, `Target Activity > Experience` (variant), `Product SKU (evar45)`, `Products`, `Revenue`, `Mobile Device Type`, `Languages`, `Date` |

The raw dataset is **not included** in this repository (see [`data/README.md`](data/README.md)). The notebook expects the Excel file to be uploaded at runtime when executed in Google Colab.

### Variants tested

| Code | Variant | Role |
|---|---|---|
| A | Original | Control |
| B | "I Want To Help" Radio Buttons | Treatment |
| C | "Yes Please / No Thanks" Radio Buttons | Treatment (disabled 4 June) |
| D | Toggle Switch Style Tabs | Treatment |
| E | Classic Style Tabs | Treatment |

## Ticketing Flow Summary

Visitors progress through the museum's online flow:

1. **Ticket selection** — choose general admission (`GAAD` / `GACH` SKUs) and/or paid exhibition tickets (`-WD-` / `-ND-` SKUs).
2. **Donation prompt** — the A/B-tested step, presenting one of five variant designs that invite an optional donation.
3. **Checkout** — payment for tickets plus any donation. A separate standalone donation checkout path also exists (≈22% of transactions).

Donations are identified via SKU patterns: `GAAD`/`GACH` with a numeric suffix, the `-WD-` exhibition donation marker, or standalone `DON` SKUs.

## Key Findings

- **Variant B is the revenue winner.** Highest average revenue per transaction (£4.36); +18.5% vs control (statistically significant, p < 0.001).
- **Variant E is the donation-rate winner.** Highest donation rate (13.0%) but lower revenue per transaction (£4.25) than Variant B.
- **Variant C underperformed on every metric** — donation rate 9.77%, revenue £3.96. It was correctly discontinued after 4 June.
- **Control (A) benchmark:** donation rate 12.04%, revenue £3.68/transaction.
- **No significant difference** between A vs E on donation rate, or between B vs E on revenue.
- **Test fairness:** chi-squared test on variant distribution returned p = 0.62 — no traffic-allocation bias. The 7 June weekend spike was reflected equally across variants.
- **Audience profile:** Mobile drives **80% of transactions**; **English (UK) accounts for 98%** of language usage. Mobile UX is the dominant optimisation surface.
- **Standalone donations** represent roughly 22% of transactions — a high-potential, under-optimised flow.

## Methodology

- **Transaction-level aggregation.** Raw product-line data is grouped by `Transaction ID` to derive per-transaction revenue, donation flag, device, and language.
- **Donation classification.** SKU pattern matching on `GAAD`, `GACH`, `-WD-`, and `DON` markers (see `is_donation` in [`src/analysis.py`](src/analysis.py)).
- **Variant comparison.** Summary statistics per variant: transaction count, donation rate, mean / median / total revenue.
- **Statistical testing.**
  - Two-proportion z-tests (`statsmodels.proportions_ztest`) for pairwise donation-rate comparisons (α = 0.05).
  - Chi-squared test (`scipy.stats.chisquare`) for variant distribution fairness.
- **Segmentation.** Donation rate and revenue broken down by device type and top 5 languages.
- **Test integrity.** Daily transaction volume and cumulative volume per variant plotted to confirm even time-distribution and identify the Variant C cut-off.

## How to Run the Notebook

### Option 1 — Google Colab (recommended)

1. Open [`notebooks/natural_history_museum_ticketing_flow_analysis.ipynb`](notebooks/natural_history_museum_ticketing_flow_analysis.ipynb) in Google Colab.
2. Run the **Preparation** cell to install / import libraries.
3. When the `files.upload()` cell runs, upload `data_analyst_task_ab_test_data.xlsx`.
4. Run all remaining cells top-to-bottom.

### Option 2 — Local Jupyter

```bash
git clone https://github.com/Zhrasa/Natural-History-Museum-Ticketing-Flow-analysis.git
cd Natural-History-Museum-Ticketing-Flow-analysis
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
jupyter notebook notebooks/natural_history_museum_ticketing_flow_analysis.ipynb
```

Place the source Excel file in `data/` and update the `data_source` path in the notebook (or remove the `files.upload()` cell when running outside Colab).

### Option 3 — Python script

```bash
python src/analysis.py --input data/data_analyst_task_ab_test_data.xlsx
```

## Repository Structure

```
Natural-History-Museum-Ticketing-Flow-analysis/
├── README.md                 # This file
├── notebooks/
│   └── natural_history_museum_ticketing_flow_analysis.ipynb
├── src/
│   └── analysis.py           # Cleaned, scriptable version of the notebook logic
├── data/
│   └── README.md             # Notes on the (non-committed) source dataset
├── reports/
│   └── README.md             # Presentation deck and exported figures
├── requirements.txt
├── .gitignore
└── LICENSE
```

## Results / Conclusions

- **Roll out Variant B site-wide.** Highest revenue impact (£4.36/transaction, +18.5% vs control) with statistical significance.
- **Deprecate Variant C.** Lowest donation rate and revenue; already correctly disabled mid-test.
- **Optimise mobile donation UX.** 80% of transactions originate on mobile — larger buttons and a streamlined standalone donation flow are the highest-leverage improvements.
- **Test design was sound.** Even traffic distribution across A/B/D/E (chi-squared p = 0.62) and an equally-distributed weekend spike confirm the experiment was fairly run.

## Future Improvements

**Mid-term tests**

- **Hybrid B + E approach.** Use Variant B during ticket selection (revenue lift) and Variant E at checkout (highest donation rate) to combine strengths.
- **Tiered donation defaults.** Pre-select £5 / £10 amounts inside Variant B to nudge ticket size upward.

**Next steps**

- Monitor post-launch metrics for Variant B for 4 weeks: donation rate, revenue stability, qualitative survey feedback.
- Run exhibition-specific donation prompt tests.
- Audit the standalone checkout donation flow (≈22% of transactions) — a high-volume path with significant untapped optimisation potential.

## Source Material

The full presentation deck summarising this analysis is preserved in [`reports/`](reports/README.md).

Author of the original analysis: **Zahra Saboorian**.

## License

Released under the MIT License — see [LICENSE](LICENSE).
