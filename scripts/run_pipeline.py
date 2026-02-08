#!/usr/bin/env python3
"""Run a DocETL YAML pipeline.

Usage:
    python scripts/run_pipeline.py config/examples/product_reviews.yaml
    python scripts/run_pipeline.py pipeline.yaml --max-threads 4
    python scripts/run_pipeline.py pipeline.yaml --env .env.production
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.pipeline.runner import run_pipeline
from src.utils.console import print_cost_summary, print_pipeline_summary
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
        "--max-threads",
        type=int,
        default=None,
        help="Maximum number of parallel threads for LLM calls",
    )
    parser.add_argument(
        "--env",
        type=str,
        default=None,
        help="Path to .env file with API keys (default: .env)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable debug logging",
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Print config summary before running
    config = PipelineConfig(args.config)
    print_pipeline_summary(config)

    # Execute pipeline
    result = run_pipeline(
        config_path=args.config,
        max_threads=args.max_threads,
        env_file=args.env,
    )

    print_cost_summary(result["total_cost"], result["output_path"])


if __name__ == "__main__":
    main()
