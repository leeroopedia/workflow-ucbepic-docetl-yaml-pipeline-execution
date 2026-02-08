"""Tests for pipeline configuration loading and validation."""

import json
import tempfile
from pathlib import Path

import pytest
import yaml

from src.pipeline.config import PipelineConfig


def _write_config(tmp_path: Path, config: dict) -> Path:
    """Helper to write a YAML config to a temp file."""
    path = tmp_path / "pipeline.yaml"
    with open(path, "w") as f:
        yaml.dump(config, f)
    return path


def _minimal_config() -> dict:
    """Return a minimal valid pipeline config."""
    return {
        "default_model": "gpt-4o-mini",
        "datasets": {
            "test_ds": {
                "type": "file",
                "path": "data.json",
            }
        },
        "operations": [
            {
                "name": "test_op",
                "type": "map",
                "prompt": "Analyze: {{ input.text }}",
                "output": {"schema": {"result": "str"}},
            }
        ],
        "pipeline": {
            "steps": [
                {
                    "name": "step1",
                    "input": "test_ds",
                    "operations": ["test_op"],
                }
            ],
            "output": {
                "type": "file",
                "path": "output.json",
            },
        },
    }


class TestPipelineConfig:
    """Tests for PipelineConfig."""

    def test_load_valid_config(self, tmp_path: Path) -> None:
        config_path = _write_config(tmp_path, _minimal_config())
        config = PipelineConfig(config_path)

        assert config.default_model == "gpt-4o-mini"
        assert len(config.operations) == 1
        assert len(config.steps) == 1
        assert config.output.path == "output.json"

    def test_missing_file_raises(self) -> None:
        with pytest.raises(FileNotFoundError):
            PipelineConfig("/nonexistent/pipeline.yaml")

    def test_missing_datasets_section(self, tmp_path: Path) -> None:
        raw = _minimal_config()
        del raw["datasets"]
        config_path = _write_config(tmp_path, raw)

        with pytest.raises(ValueError, match="datasets"):
            PipelineConfig(config_path)

    def test_missing_operations_section(self, tmp_path: Path) -> None:
        raw = _minimal_config()
        del raw["operations"]
        config_path = _write_config(tmp_path, raw)

        with pytest.raises(ValueError, match="operations"):
            PipelineConfig(config_path)

    def test_undefined_operation_reference(self, tmp_path: Path) -> None:
        raw = _minimal_config()
        raw["pipeline"]["steps"][0]["operations"] = ["nonexistent_op"]
        config_path = _write_config(tmp_path, raw)

        with pytest.raises(ValueError, match="nonexistent_op"):
            PipelineConfig(config_path)

    def test_get_operation_by_name(self, tmp_path: Path) -> None:
        config_path = _write_config(tmp_path, _minimal_config())
        config = PipelineConfig(config_path)

        op = config.get_operation_by_name("test_op")
        assert op is not None
        assert op["type"] == "map"

        assert config.get_operation_by_name("missing") is None

    def test_to_dict(self, tmp_path: Path) -> None:
        config_path = _write_config(tmp_path, _minimal_config())
        config = PipelineConfig(config_path)

        d = config.to_dict()
        assert isinstance(d, dict)
        assert "datasets" in d
        assert "operations" in d
        assert "pipeline" in d

    def test_repr(self, tmp_path: Path) -> None:
        config_path = _write_config(tmp_path, _minimal_config())
        config = PipelineConfig(config_path)

        r = repr(config)
        assert "datasets=1" in r
        assert "operations=1" in r
        assert "steps=1" in r
