# Downloading the CIC-IDS2017 Dataset

## Overview

CIC-IDS2017 is a comprehensive network intrusion detection dataset created by
the Canadian Institute for Cybersecurity (CIC) at the University of New Brunswick (UNB).

- **Classes:** Benign + 14 attack types (DoS, DDoS, PortScan, Brute Force, Web Attack, Bot, Infiltration, Heartbleed)
- **Size:** ~2.8 million flow records across 7 CSV files (~450 MB total)
- **Features:** 78 traffic features extracted by CICFlowMeter

---

## Option 1 – Official UNB Download (Recommended)

1. Visit: https://www.unb.ca/cic/datasets/ids-2017.html
2. Fill in the data-request form and wait for a Google Drive link via email.
3. Download all 7 CSV files and move them to `data/CIC-IDS2017/`.

---

## Option 2 – HuggingFace Mirror

A community mirror is available at:
https://huggingface.co/datasets/muzom/CIC-IDS2017

### Using `huggingface_hub`

```bash
pip install huggingface_hub
python - <<'EOF'
from huggingface_hub import snapshot_download

snapshot_download(
    repo_id="muzom/CIC-IDS2017",
    repo_type="dataset",
    local_dir="data/CIC-IDS2017",
    ignore_patterns=["*.parquet"],   # download CSV only
)
EOF
```

### Using the `datasets` library (sample only)

```bash
pip install datasets
python - <<'EOF'
from datasets import load_dataset

# Stream a sample (first 50 000 rows) without downloading the full dataset
ds = load_dataset(
    "muzom/CIC-IDS2017",
    split="train",
    streaming=True,
)
import pandas as pd, itertools, pathlib

sample = list(itertools.islice(ds, 50_000))
df = pd.DataFrame(sample)

out = pathlib.Path("data/CIC-IDS2017")
out.mkdir(parents=True, exist_ok=True)
df.to_csv(out / "sample.csv", index=False)
print(f"Saved {len(df):,} rows to {out}/sample.csv")
EOF
```

---

## Option 3 – Synthetic Data (no download needed)

Set `SYNTHETIC_MODE=true` in your `.env` file. The ingestion pipeline will
generate realistic synthetic traffic for development and testing purposes.

---

## Expected Directory Layout After Download

```
data/
└── CIC-IDS2017/
    ├── Monday-WorkingHours.pcap_ISCX.csv
    ├── Tuesday-WorkingHours.pcap_ISCX.csv
    ├── Wednesday-workingHours.pcap_ISCX.csv
    ├── Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv
    ├── Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv
    ├── Friday-WorkingHours-Morning.pcap_ISCX.csv
    └── Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv
```

---

## Notes

- The CSV files use Windows-1252 encoding (not UTF-8); the CyberWatch loader
  handles this automatically.
- Column names may have leading/trailing spaces – the loader strips them.
- `Infinity` and `NaN` values in `Flow Bytes/s` and `Flow Packets/s` are
  replaced with `0.0` during preprocessing.
