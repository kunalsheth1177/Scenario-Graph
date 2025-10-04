# ScenarioGraph

**Config-driven autonomous driving scenario coverage validator**

ScenarioGraph is a production-quality tool that validates test coverage for autonomous driving scenarios using a graph-based taxonomy, Operational Design Domain (ODD) filtering, and coverage propagation. It helps ensure comprehensive testing of critical driving scenarios while maintaining clear traceability between tests and scenarios.

## Features

- 🏗️ **Graph-based Taxonomy**: Hierarchical scenario organization with DAG validation
- 🎯 **ODD Filtering**: Focus on scenarios relevant to your operational domain
- 📊 **Coverage Propagation**: Automatic coverage inheritance from children to parents
- 📈 **Rich Reporting**: JSON and HTML reports with interactive filtering
- 🌐 **Web Dashboard**: Streamlit-based UI for exploration and analysis
- ⚙️ **Policy Validation**: Configurable coverage policies and requirements
- 🔍 **CLI Tools**: Command-line interface for automation and CI/CD

## Quick Start

### Prerequisites

- Python 3.11 or higher
- Poetry (recommended) or pip

### Installation

```bash
# Clone the repository
git clone https://github.com/scenariograph/scenariograph.git
cd scenariograph

# Install dependencies
poetry install

# Or with pip
pip install -e .
```

### Basic Usage

```bash
# Run validation with example data
./scripts/validate.sh

# Start the web dashboard
./scripts/serve_dashboard.sh
```

## Configuration

### Taxonomy (taxonomy.yaml)

Define your scenario hierarchy as a directed acyclic graph:

```yaml
nodes:
  - id: intersections
    children: [left_turns, right_turns]
    tags: [urban]
    risk: low
    likelihood: common

  - id: left_turns
    children: [unprotected_left]
    tags: [urban, intersection]
    risk: medium
    likelihood: common

  - id: unprotected_left
    tags: [urban, intersection, vehicle_interaction]
    risk: high
    likelihood: occasional
```

**Node Fields:**
- `id`: Unique identifier (required)
- `children`: List of child node IDs (optional)
- `risk`: Risk level - `low`, `medium`, `high` (default: `low`)
- `likelihood`: Likelihood - `rare`, `occasional`, `common` (default: `rare`)
- `tags`: Categorization tags (default: `[]`)
- `attrs`: Additional attributes (default: `{}`)

### ODD (odd.yaml)

Define your Operational Design Domain constraints:

```yaml
domain:
  road_type: [urban]
  speed_limit_max: 35
  time_of_day: [day, night]
  weather: [clear, light_rain, heavy_rain]
  actors: [cars, pedestrians, cyclists]
```

### Tests (tests.yaml)

Define your test cases and their scenario coverage:

```yaml
tests:
  - id: TC_001
    title: Unprotected left turn in light traffic
    scenarios: [unprotected_left]
    env:
      time_of_day: day
      weather: clear
      speed: 25
      road_type: urban
      actors: [cars]
```

## CLI Usage

### Validate Coverage

```bash
scenariograph validate \
  --taxonomy examples/taxonomy.yaml \
  --odd examples/odd.yaml \
  --tests examples/tests.yaml \
  --outdir reports \
  --risk-threshold medium \
  --min-tests-per-high-risk 2
```

**Options:**
- `--risk-threshold`: Minimum risk level to include (`low`/`medium`/`high`)
- `--min-tests-per-high-risk`: Minimum tests required for high-risk scenarios
- `--require-variations`: Variation requirements (e.g., `time_of_day=day,night`)

### Print Graph Structure

```bash
scenariograph print-graph --taxonomy examples/taxonomy.yaml
```

### Explain a Node

```bash
scenariograph explain unprotected_left --taxonomy examples/taxonomy.yaml
```

## Coverage Logic

### ODD Filtering

A scenario is considered "in-ODD" if:
1. Its tags don't contradict ODD constraints
2. Its attributes (like `speed_max`) are within ODD limits
3. At least one tag matches ODD road types

### Coverage Propagation

When a child scenario is covered by a test, all its parent scenarios are automatically considered covered. This ensures that testing specific scenarios also validates their broader categories.

### Policy Validation

- **Minimum Tests per High-Risk**: Ensure critical scenarios have sufficient test coverage
- **Variation Requirements**: Require specific environmental variations for high-risk scenarios

## Reports

### JSON Report

Machine-readable coverage data with metadata:

```json
{
  "metadata": {
    "timestamp": "2024-01-15T10:30:00",
    "file_hashes": {...}
  },
  "counts": {
    "total_nodes": 25,
    "required_nodes": 12,
    "covered_nodes": 10,
    "coverage_percentage": 83.3
  },
  "nodes": [...],
  "policy_violations": {...}
}
```

### HTML Report

Interactive web report with:
- Summary statistics and KPIs
- Sortable/filterable scenario table
- Risk and likelihood breakdowns
- Missing scenario highlighting
- Search and filter capabilities

## Web Dashboard

The Streamlit dashboard provides:
- Real-time filtering by risk, likelihood, tags
- Coverage status visualization
- Test-to-scenario mapping
- Policy violation tracking
- Interactive exploration tools

## Development

### Running Tests

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=scenariograph --cov-report=html

# Run specific test file
poetry run pytest tests/test_coverage.py
```

### Code Quality

```bash
# Lint with ruff
poetry run ruff check .

# Type check with mypy
poetry run mypy scenariograph/

# Format code
poetry run ruff format .
```

### Project Structure

```
scenariograph/
├── scenariograph/          # Main package
│   ├── __init__.py
│   ├── cli.py              # Command-line interface
│   ├── loader.py           # YAML loading and validation
│   ├── models.py           # Pydantic data models
│   ├── taxonomy.py         # Graph construction and utilities
│   ├── odd.py              # ODD filtering logic
│   ├── coverage.py         # Coverage computation
│   ├── report.py           # Report generation
│   ├── dashboard_app.py    # Streamlit dashboard
│   └── utils.py            # Utility functions
├── examples/               # Example configurations
├── scripts/                # Helper scripts
├── tests/                  # Test suite
└── reports/                # Generated reports
```

## Limitations

- **Coverage ≠ Correctness**: High coverage doesn't guarantee test quality
- **Static Analysis**: No runtime test execution or validation
- **YAML Only**: Currently supports YAML configuration format
- **Local Development**: Designed for local development, not production deployment

## Roadmap

- [ ] OpenSCENARIO import support
- [ ] Log integration for runtime validation
- [ ] Advanced policy engine
- [ ] CI/CD integration templates
- [ ] Multi-format export (CSV, Excel)
- [ ] Scenario visualization tools
- [ ] Performance benchmarking

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass and code is linted
6. Submit a pull request

## License

MIT License - see [LICENSE](LICENSE) for details.

## Support

- 📖 [Documentation](https://scenariograph.dev/docs)
- 🐛 [Issue Tracker](https://github.com/scenariograph/scenariograph/issues)
- 💬 [Discussions](https://github.com/scenariograph/scenariograph/discussions)
- 📧 [Email](mailto:support@scenariograph.dev)

---

**ScenarioGraph** - Ensuring comprehensive autonomous driving scenario coverage, one test at a time. 🚗✨
