# Sri Lankan Retail Price Prediction

This project uses weekly Sri Lankan retail prices published by the Department
of Census and Statistics (DCS) to predict the next observed weekly price in
LKR for a selected product.

## Dataset

- **Published dataset:** [View on GitHub](https://github.com/dila72/sri-lankan-retail-price-prediction_new/blob/main/data/processed/retail_prices_panel.csv) · [Download CSV](https://raw.githubusercontent.com/dila72/sri-lankan-retail-price-prediction_new/main/data/processed/retail_prices_panel.csv)
- **Data card:** [`data/DATA_CARD.md`](data/DATA_CARD.md)
- **Source log:** [`sources.csv`](sources.csv)
- **Official source:** [DCS Open Market Retail Prices Dashboard](https://www.statistics.gov.lk/DashBoard/Prices/)

The panel has 58,072 product-period rows: 122 products across 476 weekly
periods, from `W1.Jan.2017` to `W4.Nov.2026`. It includes unavailable values
as `NaN`; see the data card for column descriptions, market coverage changes,
and other limitations.

## Refresh the dataset

From the project root, install the dependency and run:

```powershell
python -m pip install -r requirements.txt
python src/prepare_data.py
```

The script downloads the latest DCS dashboard payload, records the source in
`sources.csv`, and regenerates the raw and processed data files.

## Project status

The dataset and data card are prepared. Model training, evaluation, and the
local prediction application are forthcoming.
