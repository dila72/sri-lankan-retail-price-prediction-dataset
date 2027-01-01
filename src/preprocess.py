"""Build leakage-free next-period features from the normalized DCS price panel."""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PANEL_PATH = ROOT / "data" / "processed" / "retail_prices_panel.csv"
FEATURES_PATH = ROOT / "data" / "processed" / "retail_prices_features.csv"

REQUIRED_COLUMNS = {
    "item_id",
    "category",
    "unit",
    "week_index",
    "year",
    "month",
    "week_of_month",
    "price_lkr",
    "target_next_price_lkr",
}
PRICE_FEATURES = (
    "lag_1",
    "lag_2",
    "lag_4",
    "lag_8",
    "roll_mean_4",
    "roll_std_4",
    "roll_mean_12",
)
CALENDAR_FEATURES = ("target_year", "target_month", "target_week_of_month")
FEATURE_COLUMNS = (
    "item_id",
    "category",
    "unit",
    *CALENDAR_FEATURES,
    *PRICE_FEATURES,
)


def build_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Return one next-period training row per panel row, without future prices.

    ``lag_1`` is the current period's observed price: it is the most recent
    observation available when predicting ``target_next_price_lkr``. Rolling
    statistics include the current period and earlier periods only. Gaps in
    ``week_index`` are retained as missing weeks rather than compressed.
    """
    missing_columns = REQUIRED_COLUMNS.difference(panel.columns)
    if missing_columns:
        raise ValueError(f"Panel is missing required columns: {sorted(missing_columns)}")

    data = panel.copy()
    data["week_index"] = pd.to_numeric(data["week_index"], errors="raise")
    if data["week_index"].isna().any() or (data["week_index"] % 1 != 0).any():
        raise ValueError("week_index must contain non-missing integers")
    data["week_index"] = data["week_index"].astype("int64")
    data["price_lkr"] = pd.to_numeric(data["price_lkr"], errors="raise")
    data["target_next_price_lkr"] = pd.to_numeric(
        data["target_next_price_lkr"], errors="raise"
    )

    row_keys = ["item_id", "week_index"]
    if data.duplicated(row_keys).any():
        raise ValueError("Panel must contain at most one row per item_id and week_index")

    calendar_columns = ["year", "month", "week_of_month"]
    calendar = data[["week_index", *calendar_columns]].drop_duplicates()
    if calendar["week_index"].duplicated().any():
        raise ValueError("Calendar fields must be consistent across products for each week")
    calendar_by_week = calendar.set_index("week_index")

    data = data.sort_values(row_keys, kind="stable").reset_index(drop=True)
    all_weeks = range(int(data["week_index"].min()), int(data["week_index"].max()) + 1)
    features_by_item = []

    for _, group in data.groupby("item_id", sort=False, dropna=False):
        prices = pd.Series(
            group["price_lkr"].to_numpy(dtype="float64"),
            index=group["week_index"].to_numpy(),
            dtype="float64",
        ).reindex(all_weeks)

        item_features = pd.DataFrame(index=group.index)
        item_features["lag_1"] = prices.reindex(group["week_index"].to_numpy()).to_numpy()
        item_features["lag_2"] = (
            prices.shift(1).reindex(group["week_index"].to_numpy()).to_numpy()
        )
        item_features["lag_4"] = (
            prices.shift(3).reindex(group["week_index"].to_numpy()).to_numpy()
        )
        item_features["lag_8"] = (
            prices.shift(7).reindex(group["week_index"].to_numpy()).to_numpy()
        )
        item_features["roll_mean_4"] = (
            prices.rolling(window=4, min_periods=1)
            .mean()
            .reindex(group["week_index"].to_numpy())
            .to_numpy()
        )
        item_features["roll_std_4"] = (
            prices.rolling(window=4, min_periods=2)
            .std()
            .reindex(group["week_index"].to_numpy())
            .to_numpy()
        )
        item_features["roll_mean_12"] = (
            prices.rolling(window=12, min_periods=1)
            .mean()
            .reindex(group["week_index"].to_numpy())
            .to_numpy()
        )
        features_by_item.append(item_features)

    price_features = pd.concat(features_by_item).sort_index()
    result = data[
        [
            "item_id",
            "category",
            "unit",
            "week_index",
            "target_next_price_lkr",
        ]
    ].copy()
    result["target_week_index"] = result["week_index"] + 1
    for column in calendar_columns:
        result[f"target_{column}"] = result["target_week_index"].map(
            calendar_by_week[column]
        )
    result = pd.concat([result, price_features], axis=1)
    if "period" in data.columns:
        result.insert(4, "period", data["period"])

    output_columns = [
        "item_id",
        "category",
        "unit",
        "week_index",
        "target_week_index",
    ]
    if "period" in result.columns:
        output_columns.append("period")
    output_columns.extend(CALENDAR_FEATURES)
    output_columns.extend(PRICE_FEATURES)
    output_columns.append("target_next_price_lkr")
    return result[output_columns].reset_index(drop=True)


def main() -> None:
    panel = pd.read_csv(PANEL_PATH)
    features = build_features(panel)
    features.to_csv(FEATURES_PATH, index=False)
    print(f"Feature rows: {len(features):,}")
    print(f"Features: {', '.join(FEATURE_COLUMNS)}")
    print(f"Saved to: {FEATURES_PATH}")


if __name__ == "__main__":
    main()
