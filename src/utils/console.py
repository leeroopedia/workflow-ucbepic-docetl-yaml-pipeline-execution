"""Console output and cost tracking utilities.

Provides formatted console output for pipeline execution progress,
cost summaries, and operation statistics.
"""

import logging
from typing import Any

from rich.console import Console
from rich.table import Table

logger = logging.getLogger(__name__)

console = Console()


def print_pipeline_summary(config: Any) -> None:
    """Print a summary of the pipeline configuration.

    Args:
        config: PipelineConfig instance.
    """
    table = Table(title="Pipeline Configuration")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Default Model", str(config.default_model or "not set"))
    table.add_row("Datasets", str(len(config.datasets)))
    table.add_row("Operations", str(len(config.operations)))
    table.add_row("Steps", str(len(config.steps)))
    table.add_row("Output Path", config.output.path)

    if config.output.intermediate_dir:
        table.add_row("Intermediate Dir", config.output.intermediate_dir)

    console.print(table)


def print_operations_table(operations: list[dict[str, Any]]) -> None:
    """Print a table of operation definitions.

    Args:
        operations: List of operation config dicts.
    """
    table = Table(title="Operations")
    table.add_column("#", style="dim")
    table.add_column("Name", style="cyan")
    table.add_column("Type", style="green")
    table.add_column("Model", style="yellow")

    for i, op in enumerate(operations, 1):
        table.add_row(
            str(i),
            op.get("name", "?"),
            op.get("type", "?"),
            op.get("model", "default"),
        )

    console.print(table)


def print_cost_summary(total_cost: float, output_path: str) -> None:
    """Print the final cost summary.

    Args:
        total_cost: Total LLM API cost in USD.
        output_path: Path to the output file.
    """
    console.print()
    console.print("[bold green]Pipeline completed successfully![/bold green]")
    console.print(f"  Total cost: [bold]${total_cost:.4f}[/bold]")
    console.print(f"  Output: [bold]{output_path}[/bold]")
    console.print()


def print_validation_results(errors: list[str]) -> None:
    """Print validation results.

    Args:
        errors: List of validation error messages.
    """
    if not errors:
        console.print("[bold green]Validation passed[/bold green]")
    else:
        console.print(f"[bold red]Found {len(errors)} validation error(s):[/bold red]")
        for i, error in enumerate(errors, 1):
            console.print(f"  {i}. {error}")
