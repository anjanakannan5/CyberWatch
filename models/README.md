# CyberWatch Models Directory

Trained model artifacts are stored here.

| Path | Contents |
|------|---------|
| `cyberwatch_model/` | Serialised scikit-learn pipeline (created by `make train-model`) |
| `cyberwatch_model/model.pkl` | The fitted pipeline object |
| `cyberwatch_model/label_encoder.pkl` | LabelEncoder for attack categories |
| `cyberwatch_model/metadata.json` | Training metrics, feature list, version |

## Training

```bash
make train-model
# or
python -m cyberwatch.ml.trainer
```

The trainer reads CSV files from `DATASET_DIR`, preprocesses them, trains a
Random Forest classifier, evaluates on a held-out test split, and writes the
fitted pipeline to `MODEL_PATH`.
