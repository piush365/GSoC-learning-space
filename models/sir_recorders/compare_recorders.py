"""Run the same SIR simulation with all four recorders and compare the output.

Usage (from this folder):
    python compare_recorders.py            # 50 steps, seed 42
    python compare_recorders.py --steps 200 --seed 7

For each dataset it reports, per recorder: shape, columns, dtypes, whether the
values match the in-memory DataRecorder, and how long the run took. Any
difference is a lead worth investigating (and maybe an issue on mesa/mesa).
"""

import argparse
import tempfile
import time
from pathlib import Path

import pandas as pd
from mesa.experimental.data_collection import (
    DataRecorder,
    JSONDataRecorder,
    ParquetDataRecorder,
    SQLDataRecorder,
)
from model import SIRModel, SIRScenario

DATASETS = ["people", "epidemic"]


def recorder_factories(tmp: Path):
    """Return name -> factory. File-based recorders each get their own folder."""
    return {
        "DataRecorder": lambda m: DataRecorder(m),
        "JSONDataRecorder": lambda m: JSONDataRecorder(m, output_dir=str(tmp / "json")),
        "ParquetDataRecorder": lambda m: ParquetDataRecorder(
            m, output_dir=str(tmp / "parquet")
        ),
        "SQLDataRecorder": lambda m: SQLDataRecorder(m, db_path=str(tmp / "run.db")),
    }


def run(factory, steps, seed):
    start = time.perf_counter()
    model = SIRModel(SIRScenario(rng=seed), recorder_factory=factory)
    model.run_for(steps)
    tables = {name: model.recorder.get_table_dataframe(name) for name in DATASETS}
    return tables, time.perf_counter() - start


def compare(reference: pd.DataFrame, other: pd.DataFrame) -> list[str]:
    """Describe how `other` differs from `reference` (empty list = identical)."""
    problems = []
    if list(other.columns) != list(reference.columns):
        problems.append(f"columns {list(other.columns)} != {list(reference.columns)}")
    if other.shape != reference.shape:
        problems.append(f"shape {other.shape} != {reference.shape}")
    for col in reference.columns.intersection(other.columns):
        if other[col].dtype != reference[col].dtype:
            problems.append(f"'{col}' dtype {other[col].dtype} != {reference[col].dtype}")
    if set(other.columns) == set(reference.columns) and other.shape == reference.shape:
        # Compare values regardless of column order and dtype (reported above).
        try:
            pd.testing.assert_frame_equal(
                other[list(reference.columns)].reset_index(drop=True),
                reference.reset_index(drop=True),
                check_dtype=False,
            )
        except AssertionError as e:
            problems.append("values differ: " + str(e).splitlines()[0])
    return problems


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        results = {
            name: run(factory, args.steps, args.seed)
            for name, factory in recorder_factories(Path(tmpdir)).items()
        }

    reference, _ = results["DataRecorder"]
    for dataset in DATASETS:
        print(f"\n=== dataset '{dataset}' ===")
        ref = reference[dataset]
        print(f"reference (DataRecorder): shape {ref.shape}")
        print("  dtypes: " + ", ".join(f"{c}={t}" for c, t in ref.dtypes.items()))
        for name, (tables, seconds) in results.items():
            if name == "DataRecorder":
                continue
            problems = compare(ref, tables[dataset])
            status = "matches" if not problems else "DIFFERS"
            print(f"- {name}: {status}")
            for p in problems:
                print(f"    {p}")

    print("\n=== run time ===")
    for name, (_, seconds) in results.items():
        print(f"  {name:<20} {seconds:6.2f} s")


if __name__ == "__main__":
    main()
