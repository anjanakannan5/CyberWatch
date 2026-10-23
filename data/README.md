# CyberWatch Data Directory

This directory stores all runtime data for the CyberWatch project.

## Subdirectories

| Directory | Purpose |
|-----------|---------|
| `CIC-IDS2017/` | Raw CSV files downloaded from the CIC-IDS2017 dataset |
| `archive/` | Processed / archived Parquet files |
| `checkpoints/` | Spark Structured Streaming checkpoint data |
| `cyberwatch.duckdb` | DuckDB database file (created at runtime) |

## Downloading the CIC-IDS2017 Dataset

### Option 1 – Official UNB source

1. Visit https://www.unb.ca/cic/datasets/ids-2017.html
2. Request a download link and receive the Google Drive URL via email.
3. Download all seven CSV files and place them in `data/CIC-IDS2017/`.

Expected files:
```
Monday-WorkingHours.pcap_ISCX.csv
Tuesday-WorkingHours.pcap_ISCX.csv
Wednesday-workingHours.pcap_ISCX.csv
Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv
Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv
Friday-WorkingHours-Morning.pcap_ISCX.csv
Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv
```

### Option 2 – HuggingFace mirror

```bash
pip install huggingface_hub
python -c "
from huggingface_hub import snapshot_download
snapshot_download(repo_id='muzom/CIC-IDS2017', repo_type='dataset', local_dir='data/CIC-IDS2017')
"
```

## Environment Variables

Set these in your `.env` file (copy from `.env.example`):

```
DATASET_DIR=./data/CIC-IDS2017
ARCHIVE_DIR=./data/archive
DUCKDB_PATH=./data/cyberwatch.duckdb
CHECKPOINT_DIR=./data/checkpoints
```
