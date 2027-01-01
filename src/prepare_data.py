"""Download and normalize weekly retail prices from the Sri Lanka DCS dashboard."""

import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
DASHBOARD_URL = "https://www.statistics.gov.lk/DashBoard/Prices/"
DATA_URL = "https://www.statistics.gov.lk/DashBoard/Prices/Prices_Data.php"
MONTHS = {
    name: number
    for number, name in enumerate(
        ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
        start=1,
    )
}
PERIOD_PATTERN = re.compile(r"W([1-4])\.([A-Za-z]{3,9})\.(\d{4})$")
MEASURE_PATTERN = re.compile(r"(\d+(?:\.\d+)?)\s*(kg|g|ml|l|leaves|nuts)\s*(pkt)?$", re.IGNORECASE)


def parse_unit(item_name):
    match = MEASURE_PATTERN.search(item_name)
    if match:
        quantity, measure, packet = match.groups()
        unit = f"{quantity} {measure.lower()}"
        return f"{unit} packet" if packet else unit

    final_word = item_name.rsplit(maxsplit=1)[-1].lower()
    if final_word in {"each", "bunch"}:
        return final_word
    raise ValueError(f"Could not determine package unit from product name: {item_name}")


def extract_array(source_text, variable_name):
    match = re.search(
        rf"\bvar\s+{re.escape(variable_name)}\s*=\s*(\[.*?\]);",
        source_text,
        flags=re.DOTALL,
    )
    if not match:
        raise ValueError(f"Could not find JavaScript array {variable_name!r}")

    # The dashboard represents unavailable observations as the JavaScript value ''.
    json_text = re.sub(r":\s*''(?=\s*[,}])", ':""', match.group(1))
    return json.loads(json_text)


def write_csv(path, fieldnames, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    response = requests.get(DATA_URL, timeout=60)
    response.raise_for_status()
    payload = response.content
    source_text = payload.decode("utf-8-sig")

    accessed_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    snapshot_name = f"dcs_prices_data_{accessed_at[:10]}.js"
    (RAW_DIR / snapshot_name).write_bytes(payload)

    products = extract_array(source_text, "pip")
    weekly_rows = extract_array(source_text, "prices")
    if not products or not weekly_rows:
        raise ValueError("The DCS dashboard returned an empty product list or price series")

    product_ids = [product["product"] for product in products]
    if len(product_ids) != len(set(product_ids)):
        raise ValueError("The DCS dashboard returned duplicate product identifiers")

    expected_keys = {"Date", *product_ids}
    for row in weekly_rows:
        if set(row) != expected_keys:
            raise ValueError("A weekly source row does not match the DCS product list")
    periods = [row["Date"] for row in weekly_rows]
    if len(periods) != len(set(periods)):
        raise ValueError("The DCS dashboard returned duplicate weekly periods")

    normalized_products = []
    for product in products:
        item_name = " ".join(product["name"].split())
        normalized_products.append(
            {
                "item_id": product["product"],
                "item_name": item_name,
                "category": product["category"],
                "unit": parse_unit(item_name),
            }
        )

    raw_wide_fields = ["Date", *product_ids]
    write_csv(RAW_DIR / "dcs_weekly_retail_prices_wide.csv", raw_wide_fields, weekly_rows)
    write_csv(
        RAW_DIR / "dcs_product_metadata.csv",
        ["item_id", "item_name", "category", "unit"],
        normalized_products,
    )

    panel_rows = []
    missing_price_count = 0
    for week_index, row in enumerate(weekly_rows, start=1):
        period_match = PERIOD_PATTERN.fullmatch(row["Date"])
        if not period_match:
            raise ValueError(f"Unrecognized DCS weekly period: {row['Date']}")
        week_of_month, month_name, year = period_match.groups()
        month = MONTHS.get(month_name[:3].title())
        if month is None:
            raise ValueError(f"Unrecognized month in DCS period: {row['Date']}")

        next_row = weekly_rows[week_index] if week_index < len(weekly_rows) else None
        for product in normalized_products:
            item_id = product["item_id"]
            price = row[item_id]
            next_price = next_row[item_id] if next_row is not None else ""
            if price == "":
                missing_price_count += 1
            panel_rows.append(
                {
                    **product,
                    "period": row["Date"],
                    "week_index": week_index,
                    "year": int(year),
                    "month": month,
                    "week_of_month": int(week_of_month),
                    "price_lkr": "NaN" if price == "" else price,
                    "target_next_price_lkr": "NaN" if next_price == "" else next_price,
                }
            )

    panel_fields = [
        "item_id",
        "item_name",
        "category",
        "unit",
        "period",
        "week_index",
        "year",
        "month",
        "week_of_month",
        "price_lkr",
        "target_next_price_lkr",
    ]
    panel_path = PROCESSED_DIR / "retail_prices_panel.csv"
    write_csv(panel_path, panel_fields, panel_rows)

    source_log_rows = [
        {
            "source_name": "Department of Census and Statistics (DCS), Sri Lanka",
            "resource_url": DASHBOARD_URL,
            "accessed_at_utc": accessed_at,
            "description": "Open Market Retail Prices Dashboard; weekly prices and product/category controls.",
            "periods": len(periods),
            "products": len(products),
            "coverage_start": periods[0],
            "coverage_end": periods[-1],
        },
        {
            "source_name": "Department of Census and Statistics (DCS), Sri Lanka",
            "resource_url": DATA_URL,
            "accessed_at_utc": accessed_at,
            "description": f"Raw JavaScript payload saved locally as data/raw/{snapshot_name}; raw extracts are not published.",
            "periods": len(periods),
            "products": len(products),
            "coverage_start": periods[0],
            "coverage_end": periods[-1],
        },
    ]
    write_csv(
        ROOT / "sources.csv",
        [
            "source_name",
            "resource_url",
            "accessed_at_utc",
            "description",
            "periods",
            "products",
            "coverage_start",
            "coverage_end",
        ],
        source_log_rows,
    )

    print(f"Raw source payload: {RAW_DIR / snapshot_name}")
    print(f"Raw weekly data: {RAW_DIR / 'dcs_weekly_retail_prices_wide.csv'}")
    print(f"Processed panel: {panel_path}")
    print(f"Products: {len(products)}; weekly periods: {len(periods)}; panel rows: {len(panel_rows)}")
    print(f"Coverage: {periods[0]} to {periods[-1]}; missing source prices: {missing_price_count}")


if __name__ == "__main__":
    main()
