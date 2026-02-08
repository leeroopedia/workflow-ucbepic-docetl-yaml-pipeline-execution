"""Pipeline configuration loading and validation.

Parses YAML pipeline configuration files, validates structure, and
provides typed access to datasets, operations, steps, and output settings.
"""

import logging
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, field_validator

logger = logging.getLogger(__name__)


class DatasetConfig(BaseModel):
    """Configuration for a single dataset."""

    type: str = "file"
    path: str | None = None
    source: str = "local"
    parsing: list[dict[str, str]] | None = None

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        allowed = {"file", "memory"}
        if v not in allowed:
            raise ValueError(f"Dataset type must be one of {allowed}, got '{v}'")
        return v


class OutputConfig(BaseModel):
    """Configuration for pipeline output."""

    type: str = "file"
    path: str
    intermediate_dir: str | None = None

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        if v != "file":
            raise ValueError(f"Output type must be 'file', got '{v}'")
        return v


class StepConfig(BaseModel):
    """Configuration for a single pipeline step."""

    name: str
    input: str | None = None
    operations: list[str | dict[str, Any]]


class PipelineSpec(BaseModel):
    """Configuration for the pipeline section."""

    steps: list[StepConfig]
    output: OutputConfig


class PipelineConfig:
    """Parsed and validated pipeline configuration.

    Loads a YAML configuration file and provides structured access to
    all pipeline components: datasets, operations, steps, and output.

    Args:
        yaml_path: Path to the YAML pipeline configuration file.

    Raises:
        FileNotFoundError: If the YAML file does not exist.
        ValueError: If the configuration is invalid.
    """

    def __init__(self, yaml_path: str | Path) -> None:
        self.yaml_path = Path(yaml_path)
        if not self.yaml_path.exists():
            raise FileNotFoundError(f"Pipeline config not found: {self.yaml_path}")

        self._raw = self._load_yaml()
        self._validate()

    def _load_yaml(self) -> dict[str, Any]:
        """Load and parse the YAML file."""
        logger.info("Loading pipeline config from %s", self.yaml_path)
        with open(self.yaml_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        if not isinstance(config, dict):
            raise ValueError("Pipeline config must be a YAML mapping")

        return config

    def _validate(self) -> None:
        """Validate the configuration structure."""
        required_sections = ["datasets", "operations", "pipeline"]
        for section in required_sections:
            if section not in self._raw:
                raise ValueError(f"Missing required config section: '{section}'")

        # Validate pipeline section
        pipeline_raw = self._raw["pipeline"]
        if "steps" not in pipeline_raw:
            raise ValueError("Pipeline section missing 'steps'")
        if "output" not in pipeline_raw:
            raise ValueError("Pipeline section missing 'output'")

        # Build typed objects
        self._pipeline_spec = PipelineSpec(**pipeline_raw)

        # Validate operation references in steps
        op_names = {op["name"] for op in self.operations}
        for step in self._pipeline_spec.steps:
            for op_ref in step.operations:
                ref_name = op_ref if isinstance(op_ref, str) else list(op_ref.keys())[0]
                if ref_name not in op_names:
                    raise ValueError(
                        f"Step '{step.name}' references undefined operation: '{ref_name}'"
                    )

        # Validate dataset references in steps
        ds_names = set(self.datasets.keys())
        for step in self._pipeline_spec.steps:
            if step.input and step.input not in ds_names:
                # input could reference another step name
                step_names = {s.name for s in self._pipeline_spec.steps}
                if step.input not in step_names:
                    raise ValueError(
                        f"Step '{step.name}' references undefined input: '{step.input}'"
                    )

    @property
    def raw(self) -> dict[str, Any]:
        """Raw parsed YAML configuration dict."""
        return self._raw

    @property
    def default_model(self) -> str | None:
        """Default LLM model for operations that don't specify one."""
        return self._raw.get("default_model")

    @property
    def system_prompt(self) -> dict[str, str] | str | None:
        """System prompt configuration applied to all operations."""
        return self._raw.get("system_prompt")

    @property
    def datasets(self) -> dict[str, dict[str, Any]]:
        """Dataset definitions keyed by name."""
        return self._raw.get("datasets", {})

    @property
    def operations(self) -> list[dict[str, Any]]:
        """List of operation definitions."""
        return self._raw.get("operations", [])

    @property
    def steps(self) -> list[StepConfig]:
        """Pipeline step configurations."""
        return self._pipeline_spec.steps

    @property
    def output(self) -> OutputConfig:
        """Pipeline output configuration."""
        return self._pipeline_spec.output

    @property
    def rate_limits(self) -> dict[str, Any] | None:
        """Rate limiting configuration."""
        return self._raw.get("rate_limits")

    def get_operation_by_name(self, name: str) -> dict[str, Any] | None:
        """Look up an operation definition by name.

        Args:
            name: The operation name to find.

        Returns:
            Operation config dict, or None if not found.
        """
        for op in self.operations:
            if op.get("name") == name:
                return op
        return None

    def to_dict(self) -> dict[str, Any]:
        """Return the full configuration as a dictionary.

        This is the format expected by DocETL's DSLRunner.
        """
        return dict(self._raw)

    def __repr__(self) -> str:
        n_ops = len(self.operations)
        n_steps = len(self.steps)
        n_ds = len(self.datasets)
        return (
            f"PipelineConfig(datasets={n_ds}, operations={n_ops}, "
            f"steps={n_steps}, model={self.default_model!r})"
        )
