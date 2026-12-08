"""Download the NASA N-CMAPSS dataset and extract its .h5 files.

Source: NASA Prognostics Data Repository, "Turbofan Engine Degradation Simulation-2"
(M. Chao, C. Kulkarni, K. Goebel and O. Fink, 2021).

Usage: python download_ncmapss.py [output_dir]      (default: ./data)

The archive is large (tens of GB). If the download stops, run the script again:
it resumes where it left off.
"""
from pathlib import Path
import sys
import urllib.request
import zipfile

URL = ("https://phm-datasets.s3.amazonaws.com/NASA/"
       "17.+Turbofan+Engine+Degradation+Simulation+Data+Set+2.zip")
CHUNK = 8 * 1024 * 1024


def download(url, target):
    """Download url to target, resuming a partial download if one exists."""
    done = target.stat().st_size if target.exists() else 0
    request = urllib.request.Request(url, headers={"Range": f"bytes={done}-"} if done else {})

    with urllib.request.urlopen(request) as response:
        if done and response.status != 206:
            print("Server did not resume; starting over.")
            done = 0
        total = done + int(response.headers.get("Content-Length", 0))
        mode = "ab" if done else "wb"

        with target.open(mode) as out:
            while True:
                block = response.read(CHUNK)
                if not block:
                    break
                out.write(block)
                done += len(block)
                if total:
                    print(f"\r  {done / 1e9:.2f} / {total / 1e9:.2f} GB", end="", flush=True)
    print()


def extract_h5(archive, out_dir):
    """Extract every .h5 file, looking inside nested zip files too."""
    found = 0
    for member in archive.namelist():
        name = Path(member).name
        if name.lower().endswith(".h5"):
            destination = out_dir / name
            if destination.exists():
                print(f"  Skipping {name} (already extracted)")
            else:
                print(f"  Extracting {name}")
                with archive.open(member) as src, destination.open("wb") as dst:
                    while block := src.read(CHUNK):
                        dst.write(block)
            found += 1
        elif name.lower().endswith(".zip"):
            with archive.open(member) as inner_file, zipfile.ZipFile(inner_file) as inner:
                found += extract_h5(inner, out_dir)
    return found


def main():
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data")
    out_dir.mkdir(parents=True, exist_ok=True)
    archive_path = out_dir / "N-CMAPSS.zip"

    print(f"Downloading:\n  {URL}\nto {archive_path}")
    download(URL, archive_path)

    print("Extracting .h5 files...")
    with zipfile.ZipFile(archive_path) as archive:
        count = extract_h5(archive, out_dir)
    print(f"Done: {count} .h5 files in {out_dir}")
    print("You can delete the .zip file once the .h5 files look right.")


if __name__ == "__main__":
    main()
