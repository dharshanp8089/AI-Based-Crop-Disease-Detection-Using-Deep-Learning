# Testing Documentation

Automated tests are implemented using **pytest** (including Streamlit's `AppTest` harness) and configured via `pytest.ini`.

## Running the Test Suite

From the project root (with `venv` activated):

```bash
pytest -v
```

## Test Coverage

- `tests/test_preprocessing.py`
  - Valid RGB image loading, `224×224` resizing, and `[0.0, 1.0]` normalization
  - Automatic RGBA-to-RGB conversion
  - Graceful `ValueError` handling on corrupt/invalid image bytes
  - Deterministic perceptual dHash matching for near-duplicate grouping
  - Round-trip `class_to_index` and `index_to_class` mapping consistency
- `tests/test_prediction.py`
  - Clean `ModelNotFoundError` handling when model files are missing
  - Graceful rejection of unsupported file extensions (e.g., `.txt`)
  - Prediction output schema, top-3 confidence sorting, disease info attachment, and agricultural disclaimer verification
  - End-to-end inference smoke test against the trained `.keras` model when present
- `tests/test_database.py`
  - SQLite table initialization, insertion, newest-first retrieval, and clearing
  - Validation of empty filenames and out-of-range confidence scores
- `tests/test_app.py`
  - Streamlit multi-page rendering check (`Dashboard`, `Live Leaf Scanner`, `Crop Care Guide`, `Scan History`), keyword filtering, and navigation verification
