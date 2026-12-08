# N-CMAPSS data preparation

Scripts to download NASA's N-CMAPSS turbofan engine dataset and turn its HDF5 (`.h5`) files into CSV files for analysis.

N-CMAPSS is a run-to-failure dataset: simulated engines flown on real commercial flight profiles until they fail, recorded once per second. It is described in Arias Chao et al., "Aircraft Engine Run-to-Failure Dataset under Real Flight Conditions for Prognostics and Diagnostics" (*Data*, 2021).

## Setup

```bash
pip install -r requirements.txt
```

## Steps

1. **Download** the dataset (10 `.h5` files, about 29 GB) into `data/`:

   ```bash
   python download_ncmapss.py
   ```

   The download resumes if it is interrupted.

2. **Convert** every `.h5` file in `data/` to CSV in `csv/`:

   ```bash
   python convert_ncmapss.py            # or: python convert_ncmapss.py <input_dir> <output_dir>
   ```

   Each file gives a `_dev.csv` and a `_test.csv`. The script reads 50,000 rows at a time, checks that the six arrays (W, X_s, X_v, T, Y, A) have the same number of rows, and joins them into 47 named columns. The columns are listed in [docs/variables.txt](docs/variables.txt).

3. **DS08d-010 only:** the published `N-CMAPSS_DS08d-010.h5` is 32 bytes short of its stated size and will not open. `repair_ds08d.py` pads a copy with the missing bytes and checks every dataset in it, and `convert_repaired_ds08d.py` converts that copy:

   ```bash
   python repair_ds08d.py
   python convert_repaired_ds08d.py
   ```

   So far the repaired copy still could not be read, so 9 of the 10 datasets are converted.

## Results so far

- 9 datasets converted to 18 CSV files (69.9 million rows), with row counts matching the HDF5 source.
- Each cycle is one flight (climb, cruise, descent). The cycle count restarts at 1 for each new engine unit, and RUL counts down to 0 on the last flight. Charts are in [docs/cycle_images](docs/cycle_images).

The data files themselves are not in this repository because they are too large for GitHub.

## Data source

NASA Prognostics Data Repository, "Turbofan Engine Degradation Simulation-2": M. Chao, C. Kulkarni, K. Goebel and O. Fink (2021), "Aircraft Engine Run-to-Failure Dataset under real flight conditions", NASA Ames Research Center, Moffett Field, CA.
