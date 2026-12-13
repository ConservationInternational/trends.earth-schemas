# Copilot Instructions for trends.earth-schemas

## Repository Overview

`trends.earth-schemas` is a Python package that stores schemas for internal handling of Trends.Earth analysis results. Trends.Earth is a free tool for understanding land change analysis, supporting projects from restoration monitoring to official UNCCD reports. This package provides data validation and serialization schemas using marshmallow dataclasses.

**Key Facts:**
- **Type:** Python package (~3,174 lines of code)
- **Languages:** Python 3.12-3.14 supported
- **Main Framework:** marshmallow for schema definition and validation
- **Size:** ~13MB repository, minimal complexity
- **Dependencies:** defusedxml, marshmallow, marshmallow-dataclass, GDAL (for geo-spatial functionality)
- **Downstream Dependencies:** `conservationinternational/trends.earth-algorithms` repository relies on these schemas

## Build and Testing Instructions

### Python Environment

For host-side development and tests in this checkout, use the shared venv at `../trends.earth/venv`. Run its interpreter by absolute path; don't create another environment or install Python packages system-wide. If a Python dependency or tool is missing, install it into the shared venv with `V -m pip install <package>`. The CI workflow's apt and pip commands describe its isolated runner and are not local setup instructions. The shared venv already includes GDAL bindings for tests.

### Test, Lint, and Documentation Commands

Run these commands from the repository root:

```bash
V=/home/azvoleff/Code/LandDegradation/trends.earth/venv/bin/python

# Test this checkout (use PYTHONPATH to avoid changing the venv installation).
PYTHONPATH="$PWD" "$V" -m pytest -q

# Lint and format (install ruff into the venv if it is missing).
"$V" -m ruff check --output-format=github .
"$V" -m ruff format

# Build documentation when relevant (install Sphinx packages into the venv if missing).
"$V" -m sphinx -b html docs/source docs/build
```

The test suite requires GDAL and project dependencies. Install missing Python packages into the shared venv, not system-wide. The full suite currently contains about 200 tests and should complete in a few seconds.

### Pre-commit Hooks (Optional)

The repository includes pre-commit configuration. If needed, install `pre-commit` into the shared venv and run it using that environment; don't install Python tooling system-wide. If pre-commit fails due to network timeouts, use the manual Ruff commands above.

## CI/CD and Validation

### GitHub Actions Workflows
- **test.yaml:** Runs pytest on Python 3.12-3.14 with GDAL installation
- **ruff.yaml:** Runs `ruff check --output-format=github .` for linting

### Validation Checklist
Before finishing a change:
1. Run the relevant tests with the shared venv and local checkout on `PYTHONPATH`.
2. Run `ruff check` and `ruff format` using the shared venv when code formatting or linting is relevant.
3. If a `te_schemas` change may affect downstream consumers, also run the `te_algorithms` and plugin test suites as described in the main Trends.Earth repository instructions.

### Breaking Changes Considerations
**IMPORTANT:** The `conservationinternational/trends.earth-algorithms` repository depends on these schemas. When making changes:
- **Schema modifications:** Changes to field names, types, or required fields may break downstream consumers
- **API changes:** Modifications to schema methods or validation logic should be backward-compatible
- **New fields:** Adding optional fields is generally safe; adding required fields may break existing code
- **Deprecations:** Consider deprecation warnings before removing schema fields or methods
- **Version impact:** Major schema changes may require coordinated updates in the algorithms repository

## Project Architecture

### Directory Structure
```
├── .github/workflows/     # CI/CD workflows
├── docs/source/          # Sphinx documentation
├── te_schemas/           # Main package source code
│   ├── __init__.py       # Package initialization with SchemaBase
│   ├── schemas.py        # Core schema definitions and validation
│   ├── aoi.py           # Area of Interest schemas (requires GDAL)
│   ├── results.py       # Analysis results schemas
│   ├── land_cover.py    # Land cover classification schemas
│   ├── productivity.py   # Productivity analysis schemas
│   ├── reporting.py     # Reporting schemas
│   ├── algorithms.py    # Algorithm parameter schemas
│   ├── jobs.py          # Job execution schemas
│   ├── datafile.py      # Data file handling schemas
│   └── error_recode.py  # Error handling schemas
├── tests/               # Test suite
│   ├── test_aoi.py      # AOI tests (requires GDAL)
│   ├── test_land_cover.py
│   ├── test_results.py
│   └── data/            # Test data files
├── pyproject.toml       # Modern Python packaging configuration
├── .pre-commit-config.yaml # Pre-commit hooks configuration
└── tasks.py            # Invoke task automation (version management)
```

### Core Components
- **SchemaBase:** Base class for all schemas in `te_schemas/__init__.py`
- **marshmallow schemas:** Data validation and serialization throughout package
- **GDAL integration:** Geographic data processing in `aoi.py` and tests
- **Dataclass decorators:** Modern schema definition using `@dataclass`

### Key Configuration Files
- **pyproject.toml:** Package configuration, dependencies, and metadata
- **.pre-commit-config.yaml:** ruff linting and formatting rules
- **docs/source/conf.py:** Sphinx documentation configuration
- **.readthedocs.yaml:** ReadTheDocs build configuration

## Common Pitfalls and Solutions

### GDAL Installation Issues
**Problem:** Tests fail with "No module named 'osgeo'".
**Solution:** Run tests with the Python interpreter from `../trends.earth/venv`, which includes GDAL bindings. Do not install Python packages system-wide.

### Network Timeout Issues
**Problem:** Installing a missing dependency into the shared venv fails with timeouts.
**Solution:** Retry with a longer timeout, for example `V -m pip install --timeout 300 <package>`. Do not switch to a system-wide pip install.

### Test Execution
**Problem:** Tests fail to collect or run
**Solution:** Check that tests use the shared `trends.earth/venv` interpreter and run from this repository with `PYTHONPATH="$PWD"`. Install missing Python dependencies into that venv, then rerun `"$V" -m pytest -q`.

### Import Errors
**Problem:** Import errors for te_schemas modules
**Solution:** Run from the repository root with `PYTHONPATH="$PWD"` and the shared venv interpreter.

### Documentation Build
**Problem:** Sphinx build fails
**Solution:** Install missing Sphinx packages into the shared venv, then run `V -m sphinx -b html docs/source docs/build`.

### Linting and Formatting
**Always use ruff** for code quality:
- `ruff check --output-format=github .` for CI-compatible linting
- `ruff format` for automatic formatting
- Run both through the shared `trends.earth/venv`; install Ruff there if it is missing.
- Configuration is in `.pre-commit-config.yaml`

## Trust These Instructions

These instructions are comprehensive and validated. **Only search for additional information if:**
- The documented commands fail with unexpected errors
- You need to understand specific schema implementation details
- The build environment differs significantly from the standard Python development setup

Use the shared `trends.earth/venv` for host-side setup and testing; do not install Python packages system-wide.
