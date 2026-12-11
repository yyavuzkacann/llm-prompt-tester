# LLM Prompt Testing Demo

A small Python tool for testing and comparing LLM prompts. The example use case is an
e-commerce support assistant that classifies a customer message and replies in Turkish.

Each prompt in `prompts/` is run against every scenario in `tests/cases.json`.
Each scenario is repeated several times to catch inconsistent answers.

## Requirements

- Python 3.8+
- [Ollama](https://ollama.com) (not needed for mock mode)

## Setup

```bash
ollama pull llama3.2
```

Make sure the Ollama app is running.

## Usage

Run these commands in the project folder:

```bash
python3 run.py                       # run all tests
open report.html                     # open the report (macOS)
```

## Configuration

| Environment variable | Default                  | Description          |
|----------------------|--------------------------|----------------------|
| `MODEL`              | `llama3.2`               | Ollama model name    |
| `REPEAT`             | `3`                      | Runs per scenario    |
| `OLLAMA_URL`         | `http://localhost:11434` | Ollama server address |
