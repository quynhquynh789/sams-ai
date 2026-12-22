from hashlib import sha256
from uuid import uuid4

from app.config import DATA
from app.machine_learning.preprocessing import MAX_BYTES, clean

SOURCE = DATA / "transactions.csv"

def atomic_write(path, contents):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{uuid4().hex}.tmp")
    try:
        temp.write_bytes(contents)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)

def source_bytes():
    if not SOURCE.is_file():
        raise ValueError("Generate or upload a dataset first")
    with SOURCE.open("rb") as stream:
        return stream.read(MAX_BYTES + 1)

def load(raw=None):
    if raw is None:
        raw = source_bytes()
    data, stats = clean(raw)
    return data, stats | {"fingerprint": sha256(raw).hexdigest()}

def save_source(raw):
    _, stats = load(raw)
    atomic_write(SOURCE, raw)
    return stats

def run():
    data, stats = load()
    atomic_write(DATA / "cleaned.csv", data.to_csv(index=False, date_format="%Y-%m-%d").encode())
    atomic_write(DATA / "pipeline.txt", stats["fingerprint"].encode())
    return stats

def overview():
    _, stats = load()
    marker = DATA / "pipeline.txt"
    return stats | {"pipeline": "processed" if marker.is_file() and
                    marker.read_text() == stats["fingerprint"] else "ready to process"}

def daily_revenue(data):
    return data.groupby("date")["revenue"].sum().sort_index().asfreq("D", fill_value=0).astype(float)
