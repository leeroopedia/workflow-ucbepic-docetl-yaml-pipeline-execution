"""Tests for operation validation."""

import pytest

from src.operations.validator import validate_operation, validate_jinja_template


class TestValidateOperation:
    """Tests for validate_operation."""

    def test_valid_map_operation(self) -> None:
        op = {
            "name": "extract",
            "type": "map",
            "prompt": "Extract from: {{ input.text }}",
            "output": {"schema": {"result": "str"}},
        }
        errors = validate_operation(op)
        assert len(errors) == 0

    def test_valid_reduce_operation(self) -> None:
        op = {
            "name": "aggregate",
            "type": "reduce",
            "reduce_key": "category",
            "prompt": "Summarize: {% for item in inputs %}{{ item.text }}{% endfor %}",
            "output": {"schema": {"summary": "str"}},
        }
        errors = validate_operation(op)
        assert len(errors) == 0

    def test_valid_unnest_operation(self) -> None:
        op = {
            "name": "flatten",
            "type": "unnest",
            "unnest_key": "items",
        }
        errors = validate_operation(op)
        assert len(errors) == 0

    def test_missing_name(self) -> None:
        op = {"type": "map", "prompt": "test"}
        errors = validate_operation(op)
        assert any("name" in e for e in errors)

    def test_missing_type(self) -> None:
        op = {"name": "test"}
        errors = validate_operation(op)
        assert any("type" in e for e in errors)

    def test_missing_required_field(self) -> None:
        op = {"name": "test", "type": "map"}  # missing prompt and output
        errors = validate_operation(op)
        assert len(errors) >= 1

    def test_invalid_jinja_template(self) -> None:
        op = {
            "name": "bad_template",
            "type": "map",
            "prompt": "{% if unclosed",
            "output": {"schema": {"result": "str"}},
        }
        errors = validate_operation(op)
        assert any("syntax error" in e.lower() or "jinja2" in e.lower() for e in errors)

    def test_filter_non_boolean_schema(self) -> None:
        op = {
            "name": "my_filter",
            "type": "filter",
            "prompt": "Keep this? {{ input.text }}",
            "output": {"schema": {"result": "str"}},  # should be bool
        }
        errors = validate_operation(op)
        assert any("boolean" in e.lower() for e in errors)

    def test_filter_valid_boolean_schema(self) -> None:
        op = {
            "name": "my_filter",
            "type": "filter",
            "prompt": "Keep this? {{ input.text }}",
            "output": {"schema": {"keep": "bool"}},
        }
        errors = validate_operation(op)
        assert len(errors) == 0


class TestValidateJinjaTemplate:
    """Tests for validate_jinja_template."""

    def test_valid_template(self) -> None:
        errors = validate_jinja_template("Hello {{ name }}")
        assert len(errors) == 0

    def test_valid_loop(self) -> None:
        errors = validate_jinja_template(
            "{% for item in inputs %}{{ item.text }}{% endfor %}"
        )
        assert len(errors) == 0

    def test_invalid_syntax(self) -> None:
        errors = validate_jinja_template("{% if x %}")
        assert len(errors) > 0

    def test_plain_text(self) -> None:
        errors = validate_jinja_template("Just plain text, no templates")
        assert len(errors) == 0
