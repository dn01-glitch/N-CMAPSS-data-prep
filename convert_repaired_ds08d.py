from pathlib import Path
import csv
import sys

import h5py
import numpy as np


# Usage: python convert_repaired_ds08d.py [repaired_h5] [output_dir]
SOURCE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/N-CMAPSS_DS08d-010_repaired.h5")
OUTPUT_DIR = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("csv")

CHUNK_SIZE = 50_000


def decode_names(values):
    """Decode HDF5 column names."""
    names = []

    for value in np.asarray(values).reshape(-1):
        if isinstance(value, (bytes, np.bytes_)):
            names.append(bytes(value).decode("utf-8"))
        else:
            names.append(str(value))

    return names


def ensure_2d(array):
    """Convert one-dimensional datasets into column arrays."""
    array = np.asarray(array)

    if array.ndim == 1:
        return array.reshape(-1, 1)

    return array


def get_column_names(h5, data_key, variable_key):
    dataset = h5[data_key]
    width = 1 if dataset.ndim == 1 else dataset.shape[1]

    if variable_key in h5:
        names = decode_names(h5[variable_key])

        if len(names) == width:
            return names

    return [f"{data_key}_{index}" for index in range(width)]


def get_components(h5, split):
    candidates = [
        (f"W_{split}", "W_var"),
        (f"X_s_{split}", "X_s_var"),
        (f"X_v_{split}", "X_v_var"),
        (f"T_{split}", "T_var"),
        (f"Y_{split}", "Y_var"),
        (f"A_{split}", "A_var"),
    ]

    return [
        (data_key, variable_key)
        for data_key, variable_key in candidates
        if data_key in h5
    ]


def convert_split(h5, split):
    components = get_components(h5, split)

    if not components:
        print(f"No {split} datasets found.")
        return

    row_counts = {
        data_key: h5[data_key].shape[0]
        for data_key, _ in components
    }

    if len(set(row_counts.values())) != 1:
        raise ValueError(
            f"Row counts do not match for '{split}': {row_counts}"
        )

    total_rows = next(iter(row_counts.values()))
    headers = []

    for data_key, variable_key in components:
        names = get_column_names(h5, data_key, variable_key)

        for name in names:
            unique_name = name

            if unique_name in headers:
                unique_name = f"{data_key}_{name}"

            headers.append(unique_name)

    output_path = OUTPUT_DIR / f"{SOURCE.stem}_{split}.csv"

    print(f"\nCreating: {output_path}")
    print(f"Rows: {total_rows:,}")
    print(f"Columns: {len(headers)}")
    print("Included datasets:", [key for key, _ in components])

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8",
        buffering=1024 * 1024,
    ) as output_file:

        writer = csv.writer(output_file)
        writer.writerow(headers)

        for start in range(0, total_rows, CHUNK_SIZE):
            stop = min(start + CHUNK_SIZE, total_rows)

            blocks = [
                ensure_2d(h5[data_key][start:stop])
                for data_key, _ in components
            ]

            combined = np.concatenate(blocks, axis=1)
            writer.writerows(combined)

            print(
                f"\rProcessed {stop:,}/{total_rows:,} rows",
                end="",
                flush=True,
            )

    print(f"\nFinished: {output_path}")


def main():
    if not SOURCE.exists():
        raise FileNotFoundError(
            f"Repaired file not found:\n{SOURCE}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Opening: {SOURCE}")
    print(f"File size: {SOURCE.stat().st_size:,} bytes")

    with h5py.File(SOURCE, "r") as h5:
        print("Available HDF5 keys:", list(h5.keys()))

        convert_split(h5, "dev")
        convert_split(h5, "test")

    print("\nConversion complete.")


if __name__ == "__main__":
    main()