# Workflow

The environment variable `DEPS_IMAGE` contains the Docker image with all dependencies pre-installed.
**All project code and tests MUST run inside this container:**

```bash
docker run --rm -v "$(pwd):/repo" -w /repo "$DEPS_IMAGE" python3 -m pytest tests/test_options.py::TestFieldOrdering::test_declared_field_order_is_maintained_on_dump tests/test_options.py::TestFieldOrdering::test_declared_field_order_is_maintained_on_load tests/test_options.py::TestFieldOrdering::test_nested_field_order_with_exclude_arg_is_maintained tests/test_options.py::TestFieldOrdering::test_nested_field_order_with_only_arg_is_maintained_on_dump tests/test_schema.py::TestDefaults::test_missing_inputs_are_excluded_from_dump_output tests/test_schema.py::TestDefaults::test_none_is_serialized_to_none tests/test_schema.py::TestNestedSchema::test_nested_none tests/test_schema.py::TestNestedSchema::test_nested_with_attribute_none tests/test_schema.py::TestPluckSchema::test_pluck_none -xvs
```

Do NOT `pip install` on the host — the container already has everything.
Make sure all tests passed after making changes.
