"""Single entry point for the MSME Credit Risk platform.

Usage:
    python run.py setup      # generate synthetic data + build SQLite database
    python run.py train      # feature engineering + model training + SHAP + queue
    python run.py all        # setup + train
    python run.py dashboard  # launch the Streamlit dashboard
    python run.py test       # run the pytest suite
"""
from __future__ import annotations

import argparse
import subprocess
import sys


def _python() -> str:
    return sys.executable


def setup() -> None:
    print("== Step 1/2: generating synthetic portfolio ==")
    from src.data_generation.generate import generate_all
    generate_all()
    print("\n== Step 2/2: building SQLite database ==")
    from src.database.loader import build_database
    conn = build_database()
    from src.data_quality.checks import write_quality_report
    write_quality_report(conn)
    conn.close()
    print("Setup complete.")


def train() -> None:
    from src.database.schema import connect
    from src.database.sql_analysis import save_sql_analysis
    conn = connect()
    print("== SQL analysis ==")
    save_sql_analysis(conn)
    print("== Model training ==")
    from src.models.train import train_all
    train_all(conn)
    print("== SHAP explainability ==")
    from src.explainability.shap_explain import generate_shap_artefacts
    generate_shap_artefacts()
    print("== Collections queue ==")
    from src.collections.prioritization import build_collection_queue, save_queue
    from src.models.train import _load_features
    queue = build_collection_queue(conn, _load_features(conn))
    save_queue(queue)
    conn.close()
    print("Training complete.")


def dashboard() -> None:
    subprocess.run([
        _python(), "-m", "streamlit", "run", "app/streamlit_app.py",
        "--server.headless", "false",
    ], check=False)


def test() -> None:
    subprocess.run([_python(), "-m", "pytest", "-q"], check=False)


def main() -> None:
    parser = argparse.ArgumentParser(description="MSME Credit Risk platform")
    parser.add_argument("command", choices=["setup", "train", "all", "dashboard", "test"])
    args = parser.parse_args()

    if args.command == "setup":
        setup()
    elif args.command == "train":
        train()
    elif args.command == "all":
        setup()
        train()
    elif args.command == "dashboard":
        dashboard()
    elif args.command == "test":
        test()


if __name__ == "__main__":
    main()
