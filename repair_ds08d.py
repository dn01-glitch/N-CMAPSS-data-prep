"""Repair the truncated DS08d-010 file by padding a copy with the 32 missing bytes,
then open and validate every dataset in the copy. The original file is not changed.

Usage: python repair_ds08d.py [path/to/N-CMAPSS_DS08d-010.h5]
"""
from pathlib import Path
import shutil
import sys
import h5py

source = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/N-CMAPSS_DS08d-010.h5")
repaired = source.with_name("N-CMAPSS_DS08d-010_repaired.h5")

expected_size = 2_885_034_880
actual_size = source.stat().st_size
missing = expected_size - actual_size

print(f"Actual:   {actual_size:,} bytes")
print(f"Expected: {expected_size:,} bytes")
print(f"Missing:  {missing} bytes")

if missing != 32:
    raise RuntimeError(
        f"Unexpected size difference: {missing} bytes. "
        "Stopping without modifying anything."
    )

# Preserve the downloaded file and repair a copy
shutil.copy2(source, repaired)

with repaired.open("ab") as file:
    file.write(b"\x00" * missing)

print(f"Repaired size: {repaired.stat().st_size:,} bytes")

# Open and validate every dataset, including its final row
with h5py.File(repaired, "r") as h5:
    print("\nHDF5 file opened successfully.")

    def validate(name, obj):
        if not isinstance(obj, h5py.Dataset):
            return

        print(f"{name}: shape={obj.shape}, dtype={obj.dtype}")

        # Force HDF5 to read the beginning and end of every dataset
        if obj.size > 0:
            if obj.ndim == 0:
                _ = obj[()]
            else:
                _ = obj[0]
                _ = obj[-1]

    h5.visititems(validate)

print("\nValidation passed.")
print("Use this file for conversion:")
print(repaired)