import pandas as pd

from config import START_DATE, END_DATE


def build_calendar(holidays):

    calendar = pd.DataFrame({
        "date": pd.date_range(
            START_DATE,
            END_DATE,
            freq="D"
        )
    })

    calendar["date_key"] = (
        calendar["date"]
        .dt.strftime("%Y%m%d")
        .astype(int)
    )

    calendar["year"] = calendar["date"].dt.year

    calendar["month"] = calendar["date"].dt.month

    calendar["month_name"] = (
        calendar["date"].dt.month_name()
    )

    calendar["year_month"] = (
        calendar["date"].dt.strftime("%Y-%m")
    )

    calendar["day_of_month"] = (
        calendar["date"].dt.day
    )

    calendar["weekday"] = (
        calendar["date"].dt.day_name()
    )

    calendar["is_weekend"] = (
        calendar["date"].dt.dayofweek >= 5
    )

    national = holidays.loc[
        holidays["national_public"]
    ]

    national_names = (
        national.groupby("date")["holiday_name"]
        .apply(
            lambda x: " | ".join(
                sorted(set(x))
            )
        )
        .to_dict()
    )

    calendar["national_holiday_name"] = (
        calendar["date"].map(national_names)
    )

    calendar["is_national_holiday"] = (
        calendar["national_holiday_name"].notna()
    )

    carnival_dates = holidays.loc[
        holidays["is_carnival"],
        "date"
    ]

    calendar["is_carnival"] = (
        calendar["date"].isin(carnival_dates)
    )

    calendar["holiday_group"] = (
        calendar["is_national_holiday"].map({
            True: "National Public Holiday",
            False: "Non-Holiday"
        })
    )

    assert calendar["date_key"].is_unique

    return calendar


def build_regional_holidays(holidays):

    regional = holidays.loc[
        holidays["regional_public"]
    ].copy()

    regional = regional.explode("counties")

    regional["customer_state"] = (
        regional["counties"]
        .astype("string")
        .str.replace(
            r"^BR-",
            "",
            regex=True
        )
    )

    regional = (
        regional.groupby(
            ["date", "customer_state"],
            as_index=False
        )
        .agg(
            regional_holiday_name=(
                "holiday_name",
                lambda x: " | ".join(
                    sorted(set(x))
                )
            )
        )
    )

    regional["is_regional_holiday"] = True

    assert not regional.duplicated([
        "date",
        "customer_state"
    ]).any()

    return regional
