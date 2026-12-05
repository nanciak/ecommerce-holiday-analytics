import pandas as pd

from src.transform.utils import safe_left_join


STATE_NAMES = {
    "AC": "Acre",
    "AL": "Alagoas",
    "AP": "Amapa",
    "AM": "Amazonas",
    "BA": "Bahia",
    "CE": "Ceara",
    "DF": "Federal District",
    "ES": "Espirito Santo",
    "GO": "Goias",
    "MA": "Maranhao",
    "MT": "Mato Grosso",
    "MS": "Mato Grosso do Sul",
    "MG": "Minas Gerais",
    "PA": "Para",
    "PB": "Paraiba",
    "PR": "Parana",
    "PE": "Pernambuco",
    "PI": "Piaui",
    "RJ": "Rio de Janeiro",
    "RN": "Rio Grande do Norte",
    "RS": "Rio Grande do Sul",
    "RO": "Rondonia",
    "RR": "Roraima",
    "SC": "Santa Catarina",
    "SP": "Sao Paulo",
    "SE": "Sergipe",
    "TO": "Tocantins"
}


def build_dimensions(fact, calendar):

    dim_date = calendar.copy()

    dim_date["date"] = (
        dim_date["date"].dt.strftime("%Y-%m-%d")
    )

    dim_date = dim_date[[
        "date_key",
        "date",
        "year",
        "month",
        "month_name",
        "year_month",
        "day_of_month",
        "weekday",
        "is_weekend",
        "is_national_holiday",
        "national_holiday_name",
        "is_carnival",
        "holiday_group"
    ]]

    dim_product = fact[[
        "product_id",
        "product_category",
        "product_category_name",
        "category_missing"
    ]].drop_duplicates()

    assert dim_product["product_id"].is_unique

    dim_product = (
        dim_product
        .sort_values("product_id")
        .reset_index(drop=True)
    )

    dim_product.insert(
        0,
        "product_key",
        range(1, len(dim_product) + 1)
    )

    dim_product = dim_product.rename(
        columns={
            "product_category_name": "original_category"
        }
    )

    dim_region = pd.DataFrame({
        "state_code": sorted(
            fact["customer_state"].unique()
        )
    })

    dim_region["state_name"] = (
        dim_region["state_code"].map(STATE_NAMES)
    )

    assert dim_region["state_name"].notna().all()

    dim_region.insert(
        0,
        "region_key",
        range(1, len(dim_region) + 1)
    )

    return dim_date, dim_product, dim_region


def build_warehouse_fact(
    fact,
    dim_product,
    dim_region
):

    audit = []

    result = safe_left_join(
        fact,
        dim_product[["product_id", "product_key"]],
        on="product_id",
        name="warehouse_product_key",
        audit=audit
    )

    region_lookup = dim_region[[
        "state_code",
        "region_key"
    ]].rename(
        columns={"state_code": "customer_state"}
    )

    result = safe_left_join(
        result,
        region_lookup,
        on="customer_state",
        name="warehouse_region_key",
        audit=audit
    )

    assert result[[
        "date_key",
        "product_key",
        "region_key"
    ]].notna().all().all()

    for column in [
        "date_key",
        "product_key",
        "region_key"
    ]:
        result[column] = result[column].astype(int)

    result["item_revenue_cents"] = (
        result["item_revenue"] * 100
    ).round().astype("int64")

    result["freight_cents"] = (
        result["freight_value"] * 100
    ).round().astype("int64")

    warehouse_fact = result[[
        "order_id",
        "order_item_id",
        "date_key",
        "product_key",
        "region_key",
        "item_revenue_cents",
        "freight_cents",
        "is_regional_holiday",
        "regional_holiday_name"
    ]].copy()

    assert len(warehouse_fact) == len(fact)

    assert not warehouse_fact.duplicated([
        "order_id",
        "order_item_id"
    ]).any()

    return warehouse_fact, pd.DataFrame(audit)
