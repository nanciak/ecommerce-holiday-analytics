import pandas as pd
import pytest
from pandas.errors import MergeError
from src.transform.utils import normalize_text, validate_primary_key, safe_left_join
from src.transform.staging import stage_items, stage_products, stage_holidays
from src.transform.calendar import build_calendar, build_regional_holidays

def test_text_normalization():
    x = normalize_text(pd.Series([" Brazil ", "", "NULL", "n/a", "Valid"]))
    assert x.iloc[0] == "Brazil" and x.iloc[1:4].isna().all() and x.iloc[4] == "Valid"

def test_duplicate_primary_keys_quarantined():
    q=[]
    x=validate_primary_key(pd.DataFrame({"id":["A","A","B"]}),["id"],"test",q)
    assert len(x)==1 and len(q)==2 and q[0]["reason"]=="DUPLICATE_PRIMARY_KEY"

def test_missing_primary_key_quarantined():
    q=[]
    x=validate_primary_key(pd.DataFrame({"id":["A",None]}),["id"],"test",q)
    assert len(x)==1 and len(q)==1 and q[0]["reason"]=="NULL_PRIMARY_KEY"

def test_safe_join_preserves_rows():
    audit=[]
    x=safe_left_join(pd.DataFrame({"id":[1,1,2],"price":[10,20,30]}),pd.DataFrame({"id":[1,2],"category":["A","B"]}),"id","test",audit)
    assert len(x)==3 and x.price.sum()==60 and audit[0]["row_difference"]==0

def test_safe_join_rejects_row_multiplication():
    with pytest.raises(MergeError):
        safe_left_join(pd.DataFrame({"id":[1,2]}),pd.DataFrame({"id":[1,1,2]}),"id","test",[])

def make_items(prices):
    return pd.DataFrame({"order_id":[f"order_{i}" for i in range(len(prices))],"order_item_id":1,"product_id":"P1","seller_id":"S1","price":prices,"freight_value":5})

def test_negative_price_quarantined():
    q=[]; x=stage_items(make_items([100,-10]),q)
    assert len(x)==1 and len(q)==1 and q[0]["reason"]=="INVALID_ITEM_PRICE"

def test_revenue_excludes_freight():
    x=stage_items(make_items([100]),[])
    assert x.iloc[0].item_revenue==100 and x.iloc[0].freight_value==5

def test_missing_product_category_preserved():
    q=[]; x=stage_products(pd.DataFrame({"product_id":["P1"],"product_category_name":[None]}),q)
    assert len(x)==1 and not q and x.iloc[0].product_category_name=="unknown"

def make_holidays():
    return pd.DataFrame([{"date":"2017-01-01","localName":"Ano Novo","name":"New Year","countryCode":"BR","global":True,"counties":None,"types":["Public"]},{"date":"2017-02-27","localName":"Carnaval","name":"Carnival","countryCode":"BR","global":True,"counties":None,"types":["Bank"]},{"date":"2017-07-09","localName":"Regional Holiday","name":"Regional Holiday","countryCode":"BR","global":False,"counties":["BR-SP"],"types":["Public"]}])

def test_carnival_excluded_from_public_holidays():
    x=stage_holidays(make_holidays(),[]); c=x.loc[x.is_carnival]
    assert len(c)==1 and not c.national_public.any()

def test_calendar_contains_every_day():
    x=build_calendar(stage_holidays(make_holidays(),[]))
    assert len(x)==608 and x.date_key.is_unique

def test_duplicate_holiday_dates_consolidated():
    h=make_holidays(); d=h.iloc[[0]].copy(); d["name"]="Additional Holiday"
    x=build_calendar(stage_holidays(pd.concat([h,d],ignore_index=True),[]))
    assert len(x)==608 and x.is_national_holiday.sum()==1

def test_regional_holiday_matches_sao_paulo():
    x=build_regional_holidays(stage_holidays(make_holidays(),[]))
    assert len(x)==1 and x.iloc[0].customer_state=="SP"

def test_run_log_is_valid_jsonl(tmp_path, monkeypatch):
    import json
    import src.run_tracking as tracking
    monkeypatch.setattr(tracking,"LOG_DIR",tmp_path)
    tracking.PipelineRun().finish("SUCCESS")
    tracking.PipelineRun().finish("FAILED",error="example")
    rows=[json.loads(line) for line in (tmp_path/"pipeline_runs.jsonl").read_text().splitlines()]
    assert [r["status"] for r in rows]==["SUCCESS","FAILED"]
