"""
The Dropout Signal -- full pipeline orchestrator.

Runs the required 6-step pipeline end to end (Bronze -> Silver -> Models
-> Fairness audit -> Fairness mitigation -> SHAP -> Gold), and optionally
the bonus OULAD enrichment step.

Usage:
    python run_pipeline.py            # core pipeline only
    python run_pipeline.py --bonus    # core pipeline + OULAD bonus step
"""
import argparse
import time

from src import bronze, silver, train, fairness, fairness_mitigation, explain, gold


def run_core():
    steps = [
        ("1/7 Bronze",              bronze.main),
        ("2/7 Silver",              silver.main),
        ("3/7 Train",               train.main),
        ("4/7 Fairness audit",      fairness.main),
        ("5/7 Fairness mitigation", fairness_mitigation.main),
        ("6/7 SHAP",                explain.main),
        ("7/7 Gold",                gold.main),
    ]
    for label, fn in steps:
        print(f"\n{'=' * 60}\n{label}\n{'=' * 60}")
        t0 = time.time()
        fn()
        print(f"[{label}] done in {time.time() - t0:.1f}s")


def run_bonus():
    from src import bonus_oulad
    print(f"\n{'=' * 60}\n[Bonus] OULAD enrichment\n{'=' * 60}")
    t0 = time.time()
    bonus_oulad.main()
    print(f"[Bonus] done in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run The Dropout Signal pipeline.")
    parser.add_argument("--bonus", action="store_true", help="also run the OULAD bonus enrichment step")
    parser.add_argument("--bonus-only", action="store_true", help="run only the OULAD bonus step")
    args = parser.parse_args()

    if not args.bonus_only:
        run_core()
    if args.bonus or args.bonus_only:
        run_bonus()

    print("\nAll requested pipeline stages completed. See reports/ for the write-ups"
          " and `mlflow ui --backend-store-uri sqlite:///mlflow_store/mlflow.db`"
          " to browse experiment runs and the Model Registry.")
