#!/usr/bin/env python3
"""Validate a DocETL YAML pipeline without executing it.

Checks configuration structure, Jinja2 template syntax, operation
references, and dataset file existence.

Usage:
    python scripts/validate_pipeline.py config/examples/product_reviews.yaml
    python scripts/validate_pipeline.py pipeline.yaml --verbose
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.pipeline.runner import validate_pipeline
from src.utils.console import (
    print_operations_table,
    print_pipeline_summary,
    print_validation_results,
)
from src.pipeline.config import PipelineConfig

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "config",
        type=str,
        help="Path to the YAML pipeline configuration file",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable debug logging",
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Validate
    errors = validate_pipeline(args.config)
    print_validation_results(errors)

    if not errors:
        # Show pipeline summary on success
        try:
            config = PipelineConfig(args.config)
            print_pipeline_summary(config)
            print_operations_table(config.operations)
        except Exception:
            pass

    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
