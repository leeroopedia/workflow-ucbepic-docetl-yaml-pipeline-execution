"""Tests for dataset loading and validation."""

import json
import tempfile
from pathlib import Path

import pytest

from src.dataset.loader import load_dataset, validate_dataset_schema
from src.dataset.sampler import sample_dataset


class TestLoadDataset:
    """Tests for load_dataset."""

    def test_load_json(self, tmp_path: Path) -> None:
        data = [{"name": "Alice", "score": 90}, {"name": "Bob", "score": 85}]
        path = tmp_path / "data.json"
        with open(path, "w") as f:
            json.dump(data, f)

        result = load_dataset(str(path), "json")
        assert len(result) == 2
        assert result[0]["name"] == "Alice"

    def test_load_csv(self, tmp_path: Path) -> None:
        path = tmp_path / "data.csv"
        with open(path, "w") as f:
            f.write("name,score\nAlice,90\nBob,85\n")

        result = load_dataset(str(path), "csv")
        assert len(result) == 2
        assert result[0]["name"] == "Alice"

    def test_file_not_found(self) -> None:
        with pytest.raises(FileNotFoundError):
            load_dataset("/nonexistent/data.json", "json")

    def test_unsupported_format(self, tmp_path: Path) -> None:
        path = tmp_path / "data.xml"
        path.touch()
        with pytest.raises(ValueError, match="Unsupported"):
            load_dataset(str(path), "xml")

    def test_invalid_json_structure(self, tmp_path: Path) -> None:
        path = tmp_path / "data.json"
        with open(path, "w") as f:
            json.dump({"key": "value"}, f)

        with pytest.raises(ValueError, match="list"):
            load_dataset(str(path), "json")


class TestValidateDatasetSchema:
    """Tests for validate_dataset_schema."""

    def test_consistent_schema(self) -> None:
        data = [{"a": 1, "b": 2}, {"a": 3, "b": 4}]
        warnings = validate_dataset_schema(data)
        assert len(warnings) == 0

    def test_inconsistent_schema(self) -> None:
        data = [{"a": 1, "b": 2}, {"a": 3, "c": 4}]
        warnings = validate_dataset_schema(data)
        assert len(warnings) > 0

    def test_required_keys_present(self) -> None:
        data = [{"name": "Alice", "text": "hello"}]
        warnings = validate_dataset_schema(data, required_keys=["name", "text"])
        assert len(warnings) == 0

    def test_required_keys_missing(self) -> None:
        data = [{"name": "Alice"}]
        warnings = validate_dataset_schema(data, required_keys=["name", "text"])
        assert len(warnings) == 1
        assert "text" in warnings[0]

    def test_empty_dataset(self) -> None:
        warnings = validate_dataset_schema([])
        assert "empty" in warnings[0].lower()


class TestSampleDataset:
    """Tests for sample_dataset."""

    def test_first_n(self) -> None:
        data = [{"i": i} for i in range(10)]
        result = sample_dataset(data, 3)
        assert len(result) == 3
        assert result[0]["i"] == 0

    def test_random_sample(self) -> None:
        data = [{"i": i} for i in range(100)]
        result = sample_dataset(data, 5, random_sample=True, seed=42)
        assert len(result) == 5

    def test_sample_larger_than_data(self) -> None:
        data = [{"i": i} for i in range(3)]
        result = sample_dataset(data, 10)
        assert len(result) == 3

    def test_reproducible_random(self) -> None:
        data = [{"i": i} for i in range(100)]
        r1 = sample_dataset(data, 5, random_sample=True, seed=42)
        r2 = sample_dataset(data, 5, random_sample=True, seed=42)
        assert r1 == r2
