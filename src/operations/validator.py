"""Operation validation for DocETL YAML pipeline configurations.

Validates operation definitions before execution, checking Jinja2 template
syntax, output schema formats, and required fields per operation type.
"""

import logging
from typing import Any

from jinja2 import Environment, TemplateSyntaxError, meta

logger = logging.getLogger(__name__)

# Required fields per operation type
OPERATION_REQUIRED_FIELDS: dict[str, list[str]] = {
    "map": ["name", "type", "prompt", "output"],
    "reduce": ["name", "type", "reduce_key", "prompt", "output"],
    "filter": ["name", "type", "prompt", "output"],
    "resolve": ["name", "type", "comparison_prompt"],
    "unnest": ["name", "type", "unnest_key"],
    "equijoin": ["name", "type", "comparison_prompt"],
    "split": ["name", "type", "split_key"],
    "gather": ["name", "type", "content_key", "doc_id_key", "order_key"],
    "sample": ["name", "type"],
}

# Valid output schema types
VALID_SCHEMA_TYPES = {
    "str", "int", "float", "bool",
    "list[str]", "list[int]", "list[float]", "list[bool]",
    "list[dict]",
}


def validate_operation(operation: dict[str, Any]) -> list[str]:
    """Validate a single operation configuration.

    Args:
        operation: Operation definition dict from the YAML config.

    Returns:
        List of error messages (empty if valid).
    """
    errors = []

    # Check operation has a name and type
    if "name" not in operation:
        errors.append("Operation missing required field: 'name'")
        return errors

    if "type" not in operation:
        errors.append(f"Operation '{operation.get('name')}' missing required field: 'type'")
        return errors

    op_name = operation["name"]
    op_type = operation["type"]

    # Check required fields for the operation type
    required = OPERATION_REQUIRED_FIELDS.get(op_type, ["name", "type"])
    for field in required:
        if field not in operation:
            errors.append(f"Operation '{op_name}' (type={op_type}) missing required field: '{field}'")

    # Validate prompts are valid Jinja2 templates
    for field_name in ("prompt", "comparison_prompt", "resolution_prompt", "fold_prompt", "merge_prompt"):
        if field_name in operation:
            template_errors = validate_jinja_template(operation[field_name], f"{op_name}.{field_name}")
            errors.extend(template_errors)

    # Validate output schema if present
    if "output" in operation and "schema" in operation.get("output", {}):
        schema = operation["output"]["schema"]
        if not isinstance(schema, dict):
            errors.append(f"Operation '{op_name}': output.schema must be a dict")
        else:
            for key, type_str in schema.items():
                if not isinstance(type_str, str):
                    errors.append(
                        f"Operation '{op_name}': schema type for '{key}' "
                        f"must be a string, got {type(type_str).__name__}"
                    )

    # Type-specific validation
    if op_type == "filter":
        _validate_filter_schema(operation, op_name, errors)
    elif op_type == "reduce":
        _validate_reduce_config(operation, op_name, errors)

    return errors


def _validate_filter_schema(
    operation: dict[str, Any], op_name: str, errors: list[str]
) -> None:
    """Validate filter operation has exactly one boolean output field."""
    if "output" in operation and "schema" in operation.get("output", {}):
        schema = operation["output"]["schema"]
        if isinstance(schema, dict):
            bool_fields = [k for k, v in schema.items() if v == "bool"]
            if len(bool_fields) != 1:
                errors.append(
                    f"Filter operation '{op_name}': output schema must have "
                    f"exactly one boolean field, found {len(bool_fields)}"
                )


def _validate_reduce_config(
    operation: dict[str, Any], op_name: str, errors: list[str]
) -> None:
    """Validate reduce-specific configuration."""
    reduce_key = operation.get("reduce_key")
    if reduce_key is not None:
        if not isinstance(reduce_key, (str, list)):
            errors.append(
                f"Reduce operation '{op_name}': reduce_key must be a "
                f"string or list of strings"
            )


def validate_jinja_template(template: str, context_name: str = "") -> list[str]:
    """Validate that a string is a valid Jinja2 template.

    Args:
        template: Jinja2 template string to validate.
        context_name: Name for error messages (e.g., "extract_facts.prompt").

    Returns:
        List of error messages (empty if valid).
    """
    errors = []
    env = Environment()

    try:
        parsed = env.parse(template)
        # Check which variables the template references
        referenced_vars = meta.find_undeclared_variables(parsed)
        logger.debug(
            "Template %s references variables: %s",
            context_name,
            ", ".join(sorted(referenced_vars)) or "(none)",
        )
    except TemplateSyntaxError as e:
        label = f" in {context_name}" if context_name else ""
        errors.append(f"Jinja2 syntax error{label}: {e.message} (line {e.lineno})")

    return errors
