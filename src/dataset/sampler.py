"""Dataset sampling utilities for development and testing.

Allows running pipelines on a subset of data to iterate on prompts
quickly before processing the full dataset.
"""

import logging
import random
from typing import Any

logger = logging.getLogger(__name__)


def sample_dataset(
    data: list[dict[str, Any]],
    n: int,
    random_sample: bool = False,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """Sample a subset of records from the dataset.

    Args:
        data: Full dataset as a list of dicts.
        n: Number of records to sample.
        random_sample: If True, sample randomly. If False, take the first n.
        seed: Random seed for reproducibility when random_sample is True.

    Returns:
        Sampled subset of the dataset.
    """
    if n >= len(data):
        logger.info("Sample size %d >= dataset size %d; using full dataset", n, len(data))
        return data

    if random_sample:
        rng = random.Random(seed)
        sampled = rng.sample(data, n)
        logger.info("Randomly sampled %d records (seed=%d)", n, seed)
    else:
        sampled = data[:n]
        logger.info("Took first %d records", n)

    return sampled
