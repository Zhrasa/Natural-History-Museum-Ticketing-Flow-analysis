# Data

This directory is intentionally empty in version control. The raw A/B test
data is **not committed** for privacy reasons and is excluded by
[`.gitignore`](../.gitignore).

## Expected input file

| Field | Value |
|---|---|
| Filename | `data_analyst_task_ab_test_data.xlsx` |
| Sheet | `data_analyst_task_ab_test_data` |
| Format | Microsoft Excel (`.xlsx`) |

## Schema

The notebook and [`src/analysis.py`](../src/analysis.py) expect at least the
following columns:

| Column | Description |
|---|---|
| `Date` | Transaction date |
| `Transaction ID (evar77)` | Unique identifier per transaction |
| `Target Activity > Experience` | A/B test variant assignment |
| `Products` | Product names |
| `Product SKU (evar45)` | Product SKU (used to classify donations / exhibitions) |
| `Units` | Units sold per line |
| `Revenue` | Revenue per product line |
| `Mobile Device Type` | Device category |
| `Languages` | Browser language |

## How to provide the data

- **Colab:** the notebook calls `files.upload()` — select the Excel file in the dialog.
- **Local:** place the file at `data/data_analyst_task_ab_test_data.xlsx` and run

  ```bash
  python src/analysis.py --input data/data_analyst_task_ab_test_data.xlsx
  ```

## Test window

- Duration: 28 May – 9 June 2025 (13 days)
- Total transactions: 33,238 (excluding Variant C after 4 June)

Source: Not specified in source material beyond the museum's analytics platform export.
