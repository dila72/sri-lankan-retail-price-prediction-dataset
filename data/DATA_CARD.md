# DCS Sri Lanka Weekly Retail Prices

## Dataset

The processed file, `data/processed/retail_prices_panel.csv`, contains the
Department of Census and Statistics (DCS), Sri Lanka weekly retail-price series
in tidy (one product per period) form. The source dashboard currently exposes
122 products across 476 weekly periods, from `W1.Jan.2017` through `W4.Nov.2026`
(58,072 product-period rows).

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
