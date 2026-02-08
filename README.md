# DocETL YAML Pipeline Execution

> Define and run LLM-powered data processing pipelines using declarative YAML configuration.

## Overview

### What is this?

A workflow for building and running data processing pipelines that use Large Language Models (LLMs) to extract, transform, and aggregate information from unstructured documents. Instead of writing code, you define your pipeline in a YAML file that specifies what data to load, what operations to apply, and where to save results.

### Why use this?

Processing unstructured text at scale (extracting entities from documents, analyzing reviews, classifying content) typically requires writing custom LLM orchestration code with error handling, caching, rate limiting, and cost tracking. This workflow gives you all of that through a declarative YAML configuration backed by [DocETL](https://github.com/ucbepic/docetl), so you can focus on writing good prompts rather than pipeline infrastructure.

### When to use this?

Use this workflow when you have a collection of documents (JSON, CSV, or Parquet) and need to apply LLM-powered transformations systematically. The YAML-based approach works best when your processing can be expressed as a sequence of map, reduce, filter, resolve, or unnest operations.

**Example use cases:**
- Extract structured entities from medical transcripts or legal documents
- Analyze and aggregate themes across product reviews
- Classify and filter a corpus of documents by topic
- Deduplicate and resolve entities across multiple data sources

---

## Quick Start

### Prerequisites

- Python 3.10+
- An API key for an LLM provider (OpenAI, Anthropic, Azure, etc.)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-ucbepic-docetl-yaml-pipeline-execution.git
cd workflow-ucbepic-docetl-yaml-pipeline-execution
pip install -r requirements.txt
```

### Set up API keys

```bash
cp .env.example .env
# Edit .env and add your API key
```

### Basic Usage

```bash
# Validate a pipeline configuration
python scripts/validate_pipeline.py config/examples/product_reviews.yaml

# Run a pipeline
python scripts/run_pipeline.py config/examples/product_reviews.yaml

# Inspect results
python scripts/inspect_output.py output/theme_analysis.json
```

---

## Project Structure

```
workflow-ucbepic-docetl-yaml-pipeline-execution/
├── README.md
├── requirements.txt
├── .env.example                        # Template for API keys
├── .gitignore
├── config/
│   └── examples/
│       ├── product_reviews.yaml        # Review analysis pipeline
│       └── document_classification.yaml # Document classification pipeline
├── src/
│   ├── dataset/
│   │   ├── loader.py                   # Dataset loading (JSON/CSV/Parquet)
│   │   └── sampler.py                  # Dataset sampling for development
│   ├── operations/
│   │   └── validator.py                # Operation config & Jinja2 validation
│   ├── pipeline/
│   │   ├── config.py                   # YAML config parsing & validation
│   │   └── runner.py                   # Pipeline execution via DocETL
│   └── utils/
│       └── console.py                  # Console output & cost display
├── scripts/
│   ├── run_pipeline.py                 # Execute a pipeline
│   ├── validate_pipeline.py            # Validate without executing
│   └── inspect_output.py              # Inspect output & intermediates
├── examples/
│   └── data/
│       ├── sample_reviews.json         # Sample product review data
│       └── sample_documents.json       # Sample document data
└── tests/
    ├── test_config.py                  # Config loading tests
    ├── test_dataset.py                 # Dataset loading tests
    └── test_operations.py              # Operation validation tests
```

**Why this structure?** This is organized as a data processing pipeline: `config/` holds pipeline definitions, `src/` separates concerns by responsibility (dataset handling, operation validation, pipeline orchestration), and `scripts/` provides clear entry points for each stage of the workflow. Example configs and sample data let you get started immediately.

---

## Configuration

### YAML Pipeline Format

A pipeline YAML file has four main sections:

```yaml
# 1. Global settings
default_model: gpt-4o-mini
system_prompt:
  dataset_description: a collection of product reviews
  persona: a product analyst

# 2. Datasets
datasets:
  my_data:
    type: file
    path: "data/input.json"

# 3. Operations
operations:
  - name: extract_info
    type: map
    prompt: |
      Extract key information from: {{ input.text }}
    output:
      schema:
        entities: "list[str]"
        summary: str

# 4. Pipeline steps and output
pipeline:
  steps:
    - name: extraction
      input: my_data
      operations:
        - extract_info
  output:
    type: file
    path: "output/results.json"
    intermediate_dir: "output/intermediates"
```

### Operation Types

| Type | Description | Key Fields |
|------|-------------|------------|
| `map` | Transform each document with an LLM prompt | `prompt`, `output.schema`, `model` |
| `reduce` | Group and aggregate documents | `reduce_key`, `prompt`, `output.schema` |
| `filter` | Keep/discard documents based on LLM judgment | `prompt`, `output.schema` (one bool field) |
| `resolve` | Deduplicate entities across documents | `comparison_prompt`, `resolution_prompt` |
| `unnest` | Flatten nested lists/dicts into separate records | `unnest_key`, `recursive`, `depth` |
| `split` | Split long documents into chunks | `split_key`, `method`, `method_kwargs` |
| `gather` | Add surrounding context to chunks | `content_key`, `doc_id_key`, `order_key` |

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `default_model` | LLM model for all operations | Required |
| `system_prompt` | Context applied to all LLM calls | None |
| `intermediate_dir` | Directory for operation checkpoints | None |
| `sample` | Process only N records (for development) | All records |

### Jinja2 Templates

Prompts use [Jinja2](https://jinja.palletsprojects.com/) for variable injection:

- **Map operations**: `{{ input.field_name }}` accesses fields of each document
- **Reduce operations**: `{{ inputs }}` is the list of grouped documents; `{{ inputs[0].field }}` accesses the first
- **Resolve operations**: `{{ input1.field }}` and `{{ input2.field }}` for pairwise comparison
- **Loops**: `{% for item in inputs %}{{ item.text }}{% endfor %}`

---

## Detailed Usage

### Step-by-Step Guide

#### 1. Prepare your dataset

Create a JSON file with a list of objects:

```json
[
  {"title": "Document 1", "text": "Content of first document..."},
  {"title": "Document 2", "text": "Content of second document..."}
]
```

#### 2. Write your pipeline YAML

Define operations that process your documents. Start simple (one map operation) and add complexity incrementally.

#### 3. Validate the configuration

```bash
python scripts/validate_pipeline.py your_pipeline.yaml
```

This checks YAML structure, Jinja2 template syntax, operation references, and dataset file existence without making any LLM calls.

#### 4. Run the pipeline

```bash
python scripts/run_pipeline.py your_pipeline.yaml
```

Or use DocETL's CLI directly:

```bash
docetl run your_pipeline.yaml
```

#### 5. Inspect results

```bash
# View output summary
python scripts/inspect_output.py output/results.json

# List intermediate files
python scripts/inspect_output.py output/intermediates/ --list

# Show more sample records
python scripts/inspect_output.py output/results.json --limit 10
```

### Advanced Options

```bash
# Limit parallel LLM calls
python scripts/run_pipeline.py pipeline.yaml --max-threads 4

# Use a specific .env file
python scripts/run_pipeline.py pipeline.yaml --env .env.production

# Debug logging
python scripts/run_pipeline.py pipeline.yaml --verbose
```

### Iterating on Prompts

The `intermediate_dir` setting saves results after each operation. When you re-run the pipeline:
- Operations with unchanged config reuse cached results
- Only modified operations re-execute
- LLM responses are cached to disk to avoid redundant API calls

This makes prompt iteration fast: change a prompt, re-run, and only that operation re-processes.

---

## Development

### Running Tests

```bash
pip install pytest
pytest tests/ -v
```

### Code Style

The project uses standard Python conventions with type hints on all function signatures.

---

## References

- [DocETL Repository](https://github.com/ucbepic/docetl)
- [DocETL Documentation](https://ucbepic.github.io/docetl)
- [Mining Product Reviews Tutorial](https://ucbepic.github.io/docetl/examples/mining-product-reviews)
- [DocETL Paper (arXiv)](https://arxiv.org/abs/2410.12189)

---

## License

MIT
