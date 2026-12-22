"""python main.py --simulate          # demo on synthetic data
   python main.py --data ./mydata     # CSVs: consumers, readings, dts, dt_readings, feeder"""
import argparse
from pathlib import Path
import pandas as pd
from losslens import balance, evaluate, optimise, quality, scoring, simulate
from losslens.config import Config

def main():
    ap = argparse.ArgumentParser()
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--simulate", action="store_true")
    src.add_argument("--data", type=Path)
    ap.add_argument("--out", type=Path, default=Path("outputs"))
    ap.add_argument("--capacity", type=int, default=50)
    a = ap.parse_args()
    cfg = Config()
    data = simulate.simulate(cfg) if a.simulate else {
        n: pd.read_csv(a.data / f"{n}.csv") for n in quality.SCHEMA}
    data, issues = quality.validate(data)
    bal = balance.reconcile(data, cfg)
    sc = scoring.score(data, bal, cfg)
    results = {"feeder_balance": bal, "meter_next": balance.meter_next(data, bal),
               "consumer_scores": sc.reset_index(),
               "inspection_plan": optimise.plan(sc, a.capacity, cfg=cfg).reset_index()}
    if "truth" in data["consumers"]:
        results["evaluation"] = evaluate.evaluate(data, sc)
    a.out.mkdir(parents=True, exist_ok=True)
    for name, df in results.items():
        df.to_csv(a.out / f"{name}.csv", index=False)
    print("Data issues:", issues or "none")
    print(bal.round(3).to_string(index=False))
    if "evaluation" in results:
        print("\nSIMULATED data only:\n", results["evaluation"].round(2).to_string(index=False))

if __name__ == "__main__":
    main()
