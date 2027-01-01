import unittest

import pandas as pd

from src.preprocess import FEATURE_COLUMNS, build_features


def make_panel(prices, *, item_id="sample"):
    rows = []
    for week_index, price in enumerate(prices, start=1):
        rows.append(
            {
                "item_id": item_id,
                "category": "Test",
                "unit": "1 kg",
                "period": f"W{week_index}.Jan.2020",
                "week_index": week_index,
                "year": 2020,
                "month": 1,
                "week_of_month": week_index,
                "price_lkr": price,
                "target_next_price_lkr": (
                    prices[week_index] if week_index < len(prices) else float("nan")
                ),
            }
        )
    return pd.DataFrame(rows)


class BuildFeaturesTests(unittest.TestCase):
    def test_features_use_only_observations_available_at_forecast_time(self):
        panel = make_panel([10.0, 20.0, float("nan"), 40.0, 50.0])
        panel = panel.sample(frac=1, random_state=7)

        features = build_features(panel).sort_values("week_index").reset_index(drop=True)
        week_four = features.loc[3]

        self.assertEqual(week_four["lag_1"], 40.0)
        self.assertTrue(pd.isna(week_four["lag_2"]))
        self.assertEqual(week_four["lag_4"], 10.0)
        self.assertAlmostEqual(week_four["roll_mean_4"], 70.0 / 3.0)
        self.assertAlmostEqual(week_four["roll_std_4"], pd.Series([10, 20, 40]).std())
        self.assertEqual(week_four["target_next_price_lkr"], 50.0)
        self.assertEqual(week_four["target_week_index"], 5)

    def test_future_price_changes_do_not_change_earlier_features(self):
        panel = make_panel([10.0, 20.0, 30.0, 40.0, 50.0])
        changed_future = panel.copy()
        changed_future.loc[changed_future["week_index"] == 5, "price_lkr"] = 9999.0

        original_features = build_features(panel)
        changed_features = build_features(changed_future)
        for column in FEATURE_COLUMNS:
            pd.testing.assert_series_equal(
                original_features.loc[:3, column],
                changed_features.loc[:3, column],
                check_names=False,
            )

    def test_week_gaps_are_not_compressed_into_adjacent_lags(self):
        panel = make_panel([10.0, 20.0, 30.0, 40.0, 50.0])
        panel = panel.loc[panel["week_index"] != 3]

        features = build_features(panel).set_index("week_index")

        self.assertTrue(pd.isna(features.loc[4, "lag_2"]))
        self.assertEqual(features.loc[4, "lag_4"], 10.0)

    def test_calendar_features_describe_the_target_period(self):
        panel = make_panel([10.0, 20.0, 30.0])
        panel.loc[panel["week_index"] == 2, ["year", "month", "week_of_month"]] = [
            2020,
            2,
            1,
        ]
        panel.loc[panel["week_index"] == 3, ["year", "month", "week_of_month"]] = [
            2020,
            2,
            2,
        ]

        features = build_features(panel).set_index("week_index")

        self.assertEqual(features.loc[1, "target_month"], 2)
        self.assertEqual(features.loc[1, "target_week_of_month"], 1)
        self.assertTrue(pd.isna(features.loc[3, "target_month"]))

    def test_duplicate_item_period_rows_are_rejected(self):
        panel = make_panel([10.0, 20.0])
        panel = pd.concat([panel, panel.iloc[[0]]], ignore_index=True)

        with self.assertRaisesRegex(ValueError, "at most one row"):
            build_features(panel)


if __name__ == "__main__":
    unittest.main()
