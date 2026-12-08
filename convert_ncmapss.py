from pathlib import Path
import sys
import csv
import h5py
import numpy as np


# Usage: python convert_ncmapss.py [input_dir] [output_dir]
# Defaults: reads every .h5 file in ./data and writes CSVs to ./csv
INPUT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data")
OUTPUT_DIR = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("csv")

CHUNK_SIZE = 50_000


def decode_names(values):
    """Convert HDF5 byte/string arrays into ordinary Python strings."""
    values = np.asarray(values).reshape(-1)
    names = []

    for value in values:
        if isinstance(value, bytes):
            names.append(value.decode("utf-8"))
        elif isinstance(value, np.bytes_):
            names.append(value.tobytes().decode("utf-8"))
        else:
            names.append(str(value))

    return names


def inspect_h5(file_path):
    """Print every group/dataset, including shape and data type."""
    print(f"\nInspecting: {file_path.name}")

    with h5py.File(file_path, "r") as h5:
        def visitor(name, obj):
            if isinstance(obj, h5py.Dataset):
                print(
                    f"  Dataset: {name:<30} "
                    f"shape={str(obj.shape):<20} dtype={obj.dtype}"
                )
            elif isinstance(obj, h5py.Group):
                print(f"  Group:   {name}")

        h5.visititems(visitor)


def get_column_names(h5, name_key, data_key):
    """Get supplied variable names or generate fallback names."""
    data = h5[data_key]
    width = 1 if data.ndim == 1 else data.shape[1]

    if name_key in h5:
        names = decode_names(h5[name_key])

        if len(names) == width:
            return names

    return [f"{data_key}_{i}" for i in range(width)]


def ensure_2d(array):
    array = np.asarray(array)

    if array.ndim == 1:
        return array.reshape(-1, 1)

    return array


def available_components(h5, split):
    """
    Locate standard N-CMAPSS arrays.

    W   = operating/scenario variables
    X_s = measured sensor variables
    X_v = virtual sensor variables
    T   = model health parameters
    Y   = RUL target
    A   = auxiliary information
    """
    candidates = [
        (f"W_{split}", "W_var"),
        (f"X_s_{split}", "X_s_var"),
        (f"X_v_{split}", "X_v_var"),
        (f"T_{split}", "T_var"),
        (f"Y_{split}", "Y_var"),
        (f"A_{split}", "A_var"),
    ]

    return [
        (data_key, name_key)
        for data_key, name_key in candidates
        if data_key in h5
    ]


def convert_split(h5, input_name, split, output_dir):
    components = available_components(h5, split)

    if not components:
        print(f"  No '{split}' datasets found.")
        return

    row_counts = {
        data_key: h5[data_key].shape[0]
        for data_key, _ in components
    }

    if len(set(row_counts.values())) != 1:
        raise ValueError(
            f"Datasets for split '{split}' have different row counts:\n"
            f"{row_counts}"
        )

    total_rows = next(iter(row_counts.values()))
    headers = []

    for data_key, name_key in components:
        component_headers = get_column_names(h5, name_key, data_key)

        # Prevent duplicated column names
        for column in component_headers:
            if column in headers:
                column = f"{data_key}_{column}"
            headers.append(column)

    output_path = output_dir / f"{input_name}_{split}.csv"

    print(
        f"  Writing {output_path.name}: "
        f"{total_rows:,} rows, {len(headers)} columns"
    )

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8",
        buffering=1024 * 1024,
    ) as csv_file:

        writer = csv.writer(csv_file)
        writer.writerow(headers)

        for start in range(0, total_rows, CHUNK_SIZE):
            stop = min(start + CHUNK_SIZE, total_rows)
            blocks = []

            for data_key, _ in components:
                block = ensure_2d(h5[data_key][start:stop])
                blocks.append(block)

            combined = np.concatenate(blocks, axis=1)
            writer.writerows(combined)

            print(
                f"\r    Processed {stop:,}/{total_rows:,} rows",
                end="",
                flush=True,
            )

    print(f"\n  Finished: {output_path}")


def convert_file(file_path, output_dir):
    print(f"\nConverting: {file_path.name}")

    with h5py.File(file_path, "r") as h5:
        convert_split(h5, file_path.stem, "dev", output_dir)
        convert_split(h5, file_path.stem, "test", output_dir)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    h5_files = sorted(INPUT_DIR.glob("*.h5"))

    if not h5_files:
        raise FileNotFoundError(
            f"No .h5 files found in:\n{INPUT_DIR}"
        )

    print(f"Found {len(h5_files)} HDF5 files.")

    # First inspect one file to confirm its internal structure
    inspect_h5(h5_files[0])

    for file_path in h5_files:
        try:
            convert_file(file_path, OUTPUT_DIR)
        except Exception as error:
            print(f"\nFailed to convert {file_path.name}: {error}")

    print("\nConversion complete.")


if __name__ == "__main__":
    main()