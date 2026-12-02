"""Train on the real ULB dataset (creditcard.csv from "Credit Card Fraud Detection" on Kaggle).

    python scripts/train.py --csv /path/to/creditcard.csv --threshold 0.9
    TRANSACTIONS_CSV=/path/to/creditcard.csv uvicorn app.main:app
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import model  # noqa: E402

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, type=Path)
    parser.add_argument("--threshold", type=float, default=0.9)
    parser.add_argument("--model-path", type=Path, default=Path(__file__).resolve().parents[1] / "models" / "fraud.joblib")
    args = parser.parse_args()
    for key, value in model.train(args.csv, args.model_path, args.threshold).items():
        print(f"{key:<11} {value:.4f}" if isinstance(value, float) else f"{key:<11} {value}")
