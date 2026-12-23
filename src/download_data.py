import hashlib, sys, zipfile
import requests
from config import ROOT

BASE = "https://files.grouplens.org/datasets/movielens"
RAW = ROOT / "data" / "raw"
NAMES = ["ml-32m", "ml-25m"]


def file_md5(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "md5").hexdigest()


def expected_md5(name):
    r = requests.get(f"{BASE}/{name}.zip.md5", timeout=30)
    r.raise_for_status()
    return next(w for w in r.text.split() if len(w) == 32)


def fetch(name, path):
    part = path.with_suffix(".part")
    with requests.get(f"{BASE}/{name}.zip", stream=True, timeout=60) as r:
        r.raise_for_status()
        total = int(r.headers["Content-Length"])
        done, shown = 0, 0
        with open(part, "wb") as f:
            for chunk in r.iter_content(1024 * 1024):
                f.write(chunk)
                done += len(chunk)
                if done * 10 // total > shown:
                    shown = done * 10 // total
                    print(f"  {shown * 10}% ({done / 1024**2:.0f} MB)", flush=True)
    part.replace(path)


def get_dataset(name):
    path = RAW / f"{name}.zip"
    md5 = expected_md5(name)
    if path.exists() and file_md5(path) == md5:
        print(f"{path.name} already downloaded")
    else:
        print(f"Downloading {path.name}")
        fetch(name, path)
        if file_md5(path) != md5:
            path.unlink()
            raise ValueError(f"wrong checksum for {path.name}")
    print("Checksum OK, extracting")
    with zipfile.ZipFile(path) as z:
        z.extractall(RAW)


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        try:
            get_dataset(name)
        except (requests.RequestException, ValueError) as e:
            print(f"{name} failed: {e}")
            continue
        for p in sorted((RAW / name).iterdir()):
            print(f"  {p.name}: {p.stat().st_size / 1024**2:.1f} MB")
        return
    sys.exit("No dataset could be downloaded")


if __name__ == "__main__":
    main()
