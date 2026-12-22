"""Data checks. Bad rows are reported, never silently turned into theft signals."""
import pandas as pd

SCHEMA = {
    "consumers": ["consumer_id","dt_id","category","sanctioned_kw"],
    "readings": ["consumer_id","month","billed_kwh"],
    "dts": ["dt_id","rating_kva","lt_km","metered"],
    "dt_readings": ["dt_id","month","input_kwh"],
    "feeder": ["month","input_kwh"],
}

def validate(data):
    issues = []
    for name, cols in SCHEMA.items():
        missing = set(cols) - set(data[name].columns)
        if missing:
            raise ValueError(f"{name}.csv is missing columns: {sorted(missing)}")
    r = data["readings"].copy()
    dup = r.duplicated(["consumer_id","month"]).sum()
    neg = (r.billed_kwh < 0).sum()
    null = r.billed_kwh.isna().sum()
    orphan = (~r.consumer_id.isin(data["consumers"].consumer_id)).sum()
    for label, n in [("duplicate",dup),("negative",neg),("missing",null),("unknown-consumer",orphan)]:
        if n: issues.append(f"{int(n)} {label} readings dropped")
    r = r.drop_duplicates(["consumer_id","month"])
    r = r[(r.billed_kwh >= 0) & r.consumer_id.isin(data["consumers"].consumer_id)]
    expected = len(data["consumers"]) * data["feeder"].month.nunique()
    if len(r) < expected:
        issues.append(f"{expected-len(r)} consumer-months absent; energy balance may overstate loss")
    return {**data, "readings": r}, issues
