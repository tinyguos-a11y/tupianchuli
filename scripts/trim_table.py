"""Per-file trim table for the supplied artwork (normalised keys)."""
import json, os, re

ROOT = r"C:\Users\neo\Documents\deepseek-harness\default-workspace\batch_218"
SRC_DIR = os.path.join(ROOT, "playtech")

TRIM = {
    "fatchoychoysun": 0.94,
    "jmanialocohabanero": 0.94,
    "piggiesandthebankcashcollectandlink": 0.94,
    "stampederushtrident": 0.94,
}
TOP_TRIM = {"lionmania": 0.08}
DEFAULT_TRIM = 0.88

if __name__ == "__main__":
    for f in sorted(os.listdir(SRC_DIR)):
        if os.path.splitext(f)[1].lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
            continue
        stem = os.path.splitext(f)[0]
        key = re.sub(r"[^a-z0-9]+", "", stem.lower().replace("\u2019", "'"))
        print(f"{key:40s} keep={TRIM.get(key, DEFAULT_TRIM)} top={TOP_TRIM.get(key, 0.0)}")
