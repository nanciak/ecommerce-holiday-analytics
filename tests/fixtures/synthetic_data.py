import pandas as pd


def make_fixture_tables():

    orders = pd.DataFrame([
        ["O001", "C001", "delivered", "2017-01-01 10:00:00"],
        ["O002", "C002", "delivered", "2017-01-02 11:00:00"],
        ["O003", "C001", "delivered", "2017-07-09 12:00:00"],
        ["O004", "C002", "delivered", "2017-07-09 13:00:00"],
        ["O005", "C001", "delivered", "2017-02-27 09:00:00"],
        ["O006", "C001", "canceled",  "2017-03-01 09:00:00"],
        ["O007", "C002", "delivered", "2016-10-01 09:00:00"],
        ["O008", "C002", "delivered", "2017-03-02 09:00:00"]
    ], columns=[
        "order_id",
        "customer_id",
        "order_status",
        "order_purchase_timestamp"
    ])

    items = pd.DataFrame([
        ["O001", 1, "P001", "S001", 100.00, 10.00],
        ["O001", 2, "P002", "S001",  50.00,  5.00],
        ["O002", 1, "P001", "S001", 200.00, 20.00],
        ["O003", 1, "P001", "S001", 300.00, 30.00],
        ["O004", 1, "P002", "S001", 400.00, 40.00],
        ["O005", 1, "P003", "S002",  80.00,  8.00],
        ["O006", 1, "P001", "S001", 500.00, 50.00],
        ["O007", 1, "P001", "S001", 600.00, 60.00],
        ["O008", 1, "P001", "S001", -10.00,  5.00],
        ["O999", 1, "P001", "S001",  90.00,  9.00]
    ], columns=[
        "order_id",
        "order_item_id",
        "product_id",
        "seller_id",
        "price",
        "freight_value"
    ])

    customers = pd.DataFrame([
        ["C001", "SP", "sao paulo"],
        ["C002", "RJ", "rio de janeiro"]
    ], columns=[
        "customer_id",
        "customer_state",
        "customer_city"
    ])

    products = pd.DataFrame([
        ["P001", "electronics"],
        ["P002", "furniture"],
        ["P003", None]
    ], columns=[
        "product_id",
        "product_category_name"
    ])

    categories = pd.DataFrame([
        ["electronics", "electronics"],
        ["furniture", "furniture"]
    ], columns=[
        "product_category_name",
        "product_category_name_english"
    ])

    holidays = pd.DataFrame([
        {
            "date": "2017-01-01",
            "localName": "Ano Novo",
            "name": "New Year",
            "countryCode": "BR",
            "global": True,
            "counties": None,
            "types": ["Public"]
        },
        {
            "date": "2017-01-01",
            "localName": "Additional Holiday",
            "name": "Additional Holiday",
            "countryCode": "BR",
            "global": True,
            "counties": None,
            "types": ["Public"]
        },
        {
            "date": "2017-02-27",
            "localName": "Carnaval",
            "name": "Carnival",
            "countryCode": "BR",
            "global": True,
            "counties": None,
            "types": ["Bank"]
        },
        {
            "date": "2017-07-09",
            "localName": "Regional Holiday",
            "name": "Constitutionalist Revolution",
            "countryCode": "BR",
            "global": False,
            "counties": ["BR-SP"],
            "types": ["Public"]
        }
    ])

    return {
        "orders": orders,
        "items": items,
        "customers": customers,
        "products": products,
        "categories": categories,
        "holidays": holidays
    }
