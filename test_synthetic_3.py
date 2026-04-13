"""Synthetic tests verifying that None values are preserved in dump output."""

from marshmallow import Schema, fields


class SimpleSchema(Schema):
    name = fields.Str()
    value = fields.Int(allow_none=True)
    label = fields.Str(allow_none=True)


class NestedInnerSchema(Schema):
    x = fields.Int()


class OuterSchema(Schema):
    child = fields.Nested(NestedInnerSchema)
    title = fields.Str()


class DefaultsSchema(Schema):
    required_field = fields.Str()
    nullable_int = fields.Int(allow_none=True)
    nullable_str = fields.Str(allow_none=True)
    nullable_list = fields.List(fields.Str, allow_none=True)
    with_default = fields.Int(allow_none=True, dump_default=99)


def test_none_values_are_preserved_in_dump_output():
    """When a field has allow_none=True and the value IS None,
    the serialized output must include the key with a None value."""
    schema = SimpleSchema()
    data = {"name": "test", "value": None, "label": None}
    result = schema.dump(data)

    assert "value" in result, "Key 'value' should be present when value is None"
    assert result["value"] is None
    assert "label" in result, "Key 'label' should be present when value is None"
    assert result["label"] is None


def test_nested_none_is_preserved_in_dump():
    """When a nested field resolves to None, the key should still appear
    in the dump output with a None value."""
    schema = OuterSchema()
    data = {"child": None, "title": "hello"}
    result = schema.dump(data)

    assert "child" in result, "Nested field should be present when value is None"
    assert result["child"] is None


def test_multiple_none_fields_all_present():
    """All None-valued fields must appear in the dump result.
    The number of keys should match the number of input fields."""
    schema = DefaultsSchema()
    data = {
        "required_field": "ok",
        "nullable_int": None,
        "nullable_str": None,
        "nullable_list": None,
        "with_default": None,
    }
    result = schema.dump(data)

    for key in data:
        assert key in result, f"Key '{key}' missing from dump output"
        if data[key] is None:
            assert result[key] is None, f"result['{key}'] should be None, got {result[key]!r}"


def test_none_default_preserved_when_value_explicitly_none():
    """Even when dump_default is set, an explicitly provided None value
    should serialize as None, not be omitted."""
    schema = DefaultsSchema()
    result = schema.dump({
        "required_field": "present",
        "nullable_int": None,
        "nullable_str": None,
        "nullable_list": None,
        "with_default": None,
    })
    assert result["with_default"] is None


def test_dump_output_field_count_matches_schema():
    """The dump output for a complete input should contain all declared
    fields, including those with None values."""
    schema = SimpleSchema()
    data = {"name": "alice", "value": None, "label": None}
    result = schema.dump(data)
    assert len(result) == len(data), (
        f"Expected {len(data)} keys in dump output, got {len(result)}: {list(result.keys())}"
    )
