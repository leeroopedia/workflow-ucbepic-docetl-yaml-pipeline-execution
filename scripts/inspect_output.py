#!/usr/bin/env python3
"""Inspect pipeline output and intermediate results.

Displays a summary of the pipeline output file, including record
count, field names, and sample records.

Usage:
    python scripts/inspect_output.py output/results.json
    python scripts/inspect_output.py output/results.json --limit 5
    python scripts/inspect_output.py intermediates/ --list
"""

import argparse
import json
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console
from rich.table import Table
from rich import print as rprint

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

console = Console()


def inspect_json_output(path: Path, limit: int = 3) -> None:
    """Display a summary of a JSON output file.

    Args:
        path: Path to the JSON output file.
        limit: Number of sample records to display.
    """
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list):
        console.print(f"[yellow]File contains a {type(data).__name__}, not a list[/yellow]")
        rprint(data)
        return

    console.print(f"\n[bold]Output: {path}[/bold]")
    console.print(f"  Records: {len(data)}")

    if not data:
        console.print("  [yellow]Empty dataset[/yellow]")
        return

    # Show field summary
    all_keys = set()
    for record in data:
        all_keys.update(record.keys())

    console.print(f"  Fields: {', '.join(sorted(all_keys))}")

    # Show sample records
    console.print(f"\n[bold]Sample records (first {min(limit, len(data))}):[/bold]")
    for i, record in enumerate(data[:limit]):
        console.print(f"\n  [dim]--- Record {i + 1} ---[/dim]")
        for key, value in record.items():
            display_value = str(value)
            if len(display_value) > 200:
                display_value = display_value[:200] + "..."
            console.print(f"  [cyan]{key}[/cyan]: {display_value}")


def list_intermediates(dir_path: Path) -> None:
    """List intermediate result files in a directory.

    Args:
        dir_path: Path to the intermediates directory.
    """
    if not dir_path.exists():
        console.print(f"[red]Directory not found: {dir_path}[/red]")
        return

    json_files = sorted(dir_path.glob("*.json"))
    if not json_files:
        console.print(f"[yellow]No intermediate files found in {dir_path}[/yellow]")
        return

    table = Table(title=f"Intermediate Results: {dir_path}")
    table.add_column("File", style="cyan")
    table.add_column("Size", style="green")
    table.add_column("Records", style="yellow")

    for f in json_files:
        size = f.stat().st_size
        size_str = (
            f"{size / 1024 / 1024:.1f} MB" if size > 1024 * 1024
            else f"{size / 1024:.1f} KB" if size > 1024
            else f"{size} B"
        )

        try:
            with open(f, "r") as fh:
                data = json.load(fh)
            record_count = str(len(data)) if isinstance(data, list) else "N/A"
        except Exception:
            record_count = "?"

        table.add_row(f.name, size_str, record_count)

    console.print(table)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "path",
        type=str,
        help="Path to output JSON file or intermediates directory",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=3,
        help="Number of sample records to display (default: 3)",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        dest="list_mode",
        help="List intermediate files in a directory",
    )

    args = parser.parse_args()
    target = Path(args.path)

    if args.list_mode or target.is_dir():
        list_intermediates(target)
    elif target.suffix == ".json":
        inspect_json_output(target, args.limit)
    else:
        console.print(f"[red]Unsupported file type: {target.suffix}[/red]")
        sys.exit(1)


if __name__ == "__main__":
    main()
