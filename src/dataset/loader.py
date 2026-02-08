"""Dataset loading and validation for DocETL pipelines.

Handles loading datasets from JSON, CSV, and Parquet files. Validates
that data conforms to expected schemas before pipeline execution.
"""

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

SUPPORTED_FORMATS = {"json", "csv", "parquet"}


def load_dataset(path: str, file_type: str = "json") -> list[dict[str, Any]]:
    """Load a dataset from a file path.

    Args:
        path: Path to the dataset file (JSON, CSV, or Parquet).
        file_type: Format of the file. One of "json", "csv", "parquet".

    Returns:
        List of dictionaries, one per record.

    Raises:
        FileNotFoundError: If the dataset file does not exist.
        ValueError: If the file type is not supported or data is malformed.
    """
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found: {file_path}")

    file_type = file_type.lower()
    if file_type not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported file type '{file_type}'. "
            f"Supported: {', '.join(sorted(SUPPORTED_FORMATS))}"
        )

    logger.info("Loading dataset from %s (format: %s)", file_path, file_type)

    if file_type == "json":
        return _load_json(file_path)
    elif file_type == "csv":
        return _load_csv(file_path)
    elif file_type == "parquet":
        return _load_parquet(file_path)

    # Unreachable due to validation above
    raise ValueError(f"Unsupported file type: {file_type}")


def _load_json(path: Path) -> list[dict[str, Any]]:
    """Load a JSON file containing a list of objects."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list):
        raise ValueError(
            f"Expected JSON file to contain a list of objects, "
            f"got {type(data).__name__}"
        )

    if data and not isinstance(data[0], dict):
        raise ValueError(
            f"Expected each item to be a dict, "
            f"got {type(data[0]).__name__}"
        )

    logger.info("Loaded %d records from JSON", len(data))
    return data


def _load_csv(path: Path) -> list[dict[str, Any]]:
    """Load a CSV file into a list of dicts."""
    import csv

    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        data = list(reader)

    logger.info("Loaded %d records from CSV", len(data))
    return data


def _load_parquet(path: Path) -> list[dict[str, Any]]:
    """Load a Parquet file using pandas."""
    try:
        import pandas as pd
    except ImportError:
        raise ImportError(
            "pandas is required for Parquet support. "
            "Install it with: pip install pandas pyarrow"
        )

    df = pd.read_parquet(path)
    data = df.to_dict(orient="records")
    logger.info("Loaded %d records from Parquet", len(data))
    return data


def validate_dataset_schema(
    data: list[dict[str, Any]],
    required_keys: list[str] | None = None,
) -> list[str]:
    """Validate that all records have the required keys.

    Args:
        data: List of dataset records.
        required_keys: Keys that must be present in every record.
            If None, checks that all records have consistent keys.

    Returns:
        List of warning messages (empty if no issues).
    """
    if not data:
        return ["Dataset is empty"]

    warnings = []

    if required_keys is None:
        # Check for consistent schema across records
        all_keys = set(data[0].keys())
        for i, record in enumerate(data[1:], start=1):
            record_keys = set(record.keys())
            if record_keys != all_keys:
                missing = all_keys - record_keys
                extra = record_keys - all_keys
                if missing:
                    warnings.append(
                        f"Record {i} missing keys: {', '.join(sorted(missing))}"
                    )
                if extra:
                    warnings.append(
                        f"Record {i} has extra keys: {', '.join(sorted(extra))}"
                    )
    else:
        for i, record in enumerate(data):
            missing = set(required_keys) - set(record.keys())
            if missing:
                warnings.append(
                    f"Record {i} missing required keys: "
                    f"{', '.join(sorted(missing))}"
                )

    if warnings:
        logger.warning("Dataset validation found %d issues", len(warnings))
    else:
        logger.info("Dataset validation passed (%d records)", len(data))

    return warnings
