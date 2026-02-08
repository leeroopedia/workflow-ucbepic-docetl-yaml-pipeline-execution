"""Pipeline execution using DocETL's DSLRunner.

Wraps DocETL's runner to provide a clean interface for loading
configuration, executing the pipeline, and tracking costs.
"""

import logging
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from src.pipeline.config import PipelineConfig

logger = logging.getLogger(__name__)


def run_pipeline(
    config_path: str | Path,
    max_threads: int | None = None,
    env_file: str | None = None,
) -> dict[str, Any]:
    """Execute a DocETL pipeline from a YAML configuration file.

    This is the main entry point for pipeline execution. It:
    1. Loads environment variables (API keys)
    2. Parses and validates the YAML configuration
    3. Delegates execution to DocETL's DSLRunner
    4. Returns execution results and cost summary

    Args:
        config_path: Path to the YAML pipeline configuration.
        max_threads: Maximum number of parallel threads for LLM calls.
            If None, uses DocETL's default.
        env_file: Path to .env file with API keys. If None, looks for
            .env in the current directory.

    Returns:
        Dictionary containing:
            - total_cost: Total LLM API cost in USD
            - output_path: Path to the output file
            - config: The parsed pipeline configuration summary

    Raises:
        ImportError: If docetl is not installed.
        FileNotFoundError: If config file or env file not found.
        RuntimeError: If pipeline execution fails.
    """
    # Load environment variables
    env_path = Path(env_file) if env_file else Path(".env")
    if env_path.exists():
        load_dotenv(env_path)
        logger.info("Loaded environment from %s", env_path)
    else:
        logger.debug("No .env file found at %s", env_path)

    # Verify at least one API key is set
    _check_api_keys()

    # Parse and validate config
    config = PipelineConfig(config_path)
    logger.info("Pipeline config: %s", config)

    # Execute via DocETL
    total_cost = _execute_with_docetl(config, max_threads)

    return {
        "total_cost": total_cost,
        "output_path": config.output.path,
        "config": repr(config),
    }


def _check_api_keys() -> None:
    """Verify that at least one LLM API key is configured."""
    key_env_vars = [
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "AZURE_API_KEY",
        "AZURE_API_BASE",
        "GOOGLE_API_KEY",
        "COHERE_API_KEY",
    ]

    found = [var for var in key_env_vars if os.environ.get(var)]
    if not found:
        logger.warning(
            "No LLM API keys found in environment. Set at least one of: %s",
            ", ".join(key_env_vars),
        )
    else:
        logger.info(
            "Found API keys: %s",
            ", ".join(found),
        )


def _execute_with_docetl(
    config: PipelineConfig,
    max_threads: int | None,
) -> float:
    """Execute the pipeline using DocETL's DSLRunner.

    Args:
        config: Validated pipeline configuration.
        max_threads: Maximum parallel threads.

    Returns:
        Total LLM API cost in USD.
    """
    try:
        from docetl.runner import DSLRunner
    except ImportError:
        raise ImportError(
            "docetl is not installed. Install it with:\n"
            "  pip install docetl\n"
            "Or install all dependencies:\n"
            "  pip install -r requirements.txt"
        )

    logger.info("Initializing DSLRunner...")
    runner = DSLRunner(config.to_dict(), max_threads=max_threads)

    logger.info("Starting pipeline execution...")
    total_cost = runner.load_run_save()

    logger.info("Pipeline completed. Total cost: $%.4f", total_cost)
    return total_cost


def validate_pipeline(config_path: str | Path) -> list[str]:
    """Validate a pipeline configuration without executing it.

    Parses the YAML, validates structure, checks Jinja2 templates,
    and verifies operation references.

    Args:
        config_path: Path to the YAML pipeline configuration.

    Returns:
        List of validation errors (empty if valid).
    """
    from src.operations.validator import validate_operation

    errors = []

    try:
        config = PipelineConfig(config_path)
    except (FileNotFoundError, ValueError) as e:
        return [str(e)]

    # Validate each operation
    for op in config.operations:
        op_errors = validate_operation(op)
        errors.extend(op_errors)

    # Validate dataset files exist
    for ds_name, ds_config in config.datasets.items():
        if ds_config.get("type") == "file":
            ds_path = ds_config.get("path")
            if ds_path and not Path(ds_path).exists():
                errors.append(
                    f"Dataset '{ds_name}': file not found: {ds_path}"
                )

    return errors
