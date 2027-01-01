# DCS Sri Lanka Weekly Retail Prices

## Dataset

The processed file, `data/processed/retail_prices_panel.csv`, contains the
Department of Census and Statistics (DCS), Sri Lanka weekly retail-price series
in tidy (one product per period) form. The source dashboard currently exposes
122 products across 476 weekly periods, from `W1.Jan.2017` through `W4.Nov.2026`
(58,072 product-period rows).

The derived `data/processed/retail_prices_features.csv` file also contains
58,072 rows, with leakage-free lag, rolling, and target-period calendar
features for the next-period prediction task. Both processed CSVs are published
in the project repository.

## Source and coverage

- DCS Open Market Retail Prices Dashboard:
  <https://www.statistics.gov.lk/DashBoard/Prices/>
- Underlying dashboard data payload:
  <https://www.statistics.gov.lk/DashBoard/Prices/Prices_Data.php>
- The dashboard describes collection from Colombo-area markets. It notes a
  change in the listed market coverage beginning in February 2023. The dataset
  is therefore not a national Sri Lanka retail-price panel.
- `sources.csv` records the URLs, access time, and source coverage. Original
  downloaded payload and extracted wide data are created locally under
  `data/raw/` when the preparation script runs; raw extracts are excluded from
  the public repository.

## Columns

| Column | Description |
|---|---|
| `item_id` | DCS product identifier. |
| `item_name` | Human-readable product label from DCS. |
| `category` | DCS product category. |
| `unit` | Consistent package/unit label for that product (for example `1 kg`, `each`, or `bunch`). |
| `period` | DCS weekly period label, such as `W1.Jan.2017`; the source does not provide an exact observation date. |
| `week_index` | Chronological one-based index of the source weekly periods. |
| `year` | Calendar year parsed from `period`. |
| `month` | Calendar month number parsed from `period`. |
| `week_of_month` | DCS week number (1–4) parsed from `period`. |
| `price_lkr` | Weekly retail price in Sri Lankan rupees for the listed product unit. |
| `target_next_price_lkr` | That product's price in the next source period, created by shifting one weekly row within the product. |

Unavailable source observations are encoded as `NaN`, not zero. Numeric zeros
that are actually present in the DCS source are retained as reported. The final
period has no next-period target and is also `NaN`. For model training, rows
without an observed target must be excluded, and all features must be computed
using past observations only.

## Derived feature file columns

The feature CSV includes `item_id`, `category`, and `unit` for product
identification, plus `week_index`, `target_week_index`, and `period` as row and
time identifiers. Use `FEATURE_COLUMNS` in `src/preprocess.py` for the
predictor-column list; identifiers and the target are not predictors.

| Column(s) | Description |
|---|---|
| `target_year`, `target_month`, `target_week_of_month` | Calendar fields of the next source period, which is known from the DCS weekly sequence. |
| `lag_1` | Current period's price, the latest observation available to predict the next period. |
| `lag_2`, `lag_4`, `lag_8` | Price respectively 1, 3, and 7 source periods before the current period. |
| `roll_mean_4`, `roll_std_4` | Mean and sample standard deviation over the current and previous 3 source periods. |
| `roll_mean_12` | Mean over the current and previous 11 source periods. |
| `target_next_price_lkr` | Supervised label; never include this column in model predictors. |

Rolling means use available prices in their window and remain missing if no
window observations exist. Standard deviation is missing unless at least two
prices are available. Missing weeks are retained as missing values rather than
compressed out. The final period has no next-period calendar fields or label.
Holiday flags are not included because the source periods do not contain exact
observation dates.

## Limitations

- DCS displays weekly periods, not exact observation dates; `week_index`
  preserves the published chronological ordering.
- The source contains unavailable product-period observations. Missingness may
  reflect market availability or reporting and should not be imputed as zero.
- The dashboard notes a market-coverage change from February 2023. This may
  affect comparability over time.
- This is a DCS dashboard extract, not a separately validated or official
  downloadable microdata file. Cite DCS and check its current reuse terms before
  redistributing the raw extract.
- Coverage ends at the newest period present in the dashboard response at the
  recorded access time; the dashboard was not current through January 2027
  during this download.
