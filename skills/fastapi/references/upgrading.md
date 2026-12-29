# FastAPI upgrade notes

Read the release notes for every version crossed; these change behavior.

| Version | Change |
|---|---|
| 0.137 | `router.routes` is a tree, not a flat list of `APIRoute`. Code that iterates or edits it breaks; use `iter_route_contexts()` (0.137.2). |
| 0.146 | `FastAPI(root_path=...)` deprecated: `fastapi run --root-path ...`. |
| 0.147, 0.162 | Omitted `bool` form fields: `False` from 0.147, back to the declared default (or a missing-field error) from 0.162. HTML checkboxes: default `False`. |
| 0.148 | Defaults of omitted query/header/cookie/form params are not validated (`validate_default=True` to opt in) nor counted in `exclude_unset`. |
| 0.149, 0.150 | Empty form values in form models, and unselected file inputs, count as missing. |
| 0.151 | JSON `null` is distinct from an omitted body value. |
| 0.155 | `**extra` removed from `Query`, `Body`, etc.: use `json_schema_extra`. |
| 0.160 | A parameter model's `extra="forbid"` also rejects fields declared by sibling params or dependencies in the same location. |
