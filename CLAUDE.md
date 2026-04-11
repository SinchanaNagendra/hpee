# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI Development Orchestrator — a Human-in-the-Loop pipeline that uses specialized AI agents to generate, test, review, and validate Python code. Users interact through 3 checkpoints where they can approve, reject, or edit the AI's output.

## Commands

```bash
# Run the CLI (all modes)
python -m src.orchestrator.main generate "build a calculator"
python -m src.orchestrator.main validate path/to/file.py
python -m src.orchestrator.main complete path/to/skeleton.py "implement all functions"
python -m src.orchestrator.main project "build a FastAPI REST API for tasks" --name taskapi --type fastapi

# Tests
python -m pytest tests/ -v                              # all tests
python -m pytest tests/test_exceptions.py -v            # single file
python -m pytest tests/test_scaffold.py::test_from_source_code -v  # single test

# Install for development
pip install -e .

# Lint
ruff check src/ tests/
```

## Environment Setup

Requires a `.env` file with `GEMINI_API_KEY`. See `.env.example`. The LLM client (GeminiClient) uses the OpenAI-compatible API to reach Gemini 2.5 Flash.

## Architecture

The pipeline runs: **Coder → Checkpoint 1 → Tester → Checkpoint 2 → Reviewer → Validator → Checkpoint 3**. Each checkpoint pauses for human input (approve/reject/edit). On rejection, the loop restarts from Coder with accumulated feedback. Max 3 retries.

### Key data flow

- **`WorkflowContext`** (`core/context.py`) is the single state object threaded through every agent and checkpoint. It holds source code, test results, feedback items, metrics, code history snapshots, and pipeline stage. Every agent's `execute()` method receives and returns this context.
- **`FeedbackItem`** (`core/context.py`) is the structured feedback unit — has source (human/reviewer/tester/validator), severity, location, description, and resolved flag. Unresolved items from the previous iteration are fed back to the Coder agent for fixing.
- **`WorkflowOrchestrator`** (`core/workflow.py`) drives the loop. Its `run()` method is decomposed into `_execute_coding_stage()`, `_checkpoint_code()`, `_execute_testing_stage()`, etc. All agents and FileManager are injected via constructor with defaults — use this for test mocking.

### Agent contract

All agents inherit `BaseAgent` (`agents/base.py`) and implement `execute(context: WorkflowContext) -> WorkflowContext`. On success they set `context.success = True`. On failure they set `context.success = False` and `context.error_message`.

- **CoderAgent** (`agents/coder.py`): Routes by mode — `GENERATE`, `VALIDATE`, `HYBRID`, or project mode. Uses `_llm_code_request()` shared helper for all LLM calls. Caches prompts in `_prompt_cache`. Uses `CODE_RESPONSE_SCHEMA` for structured JSON output (`{"files": [{"path": ..., "source_code": ...}]}`).
- **TesterAgent** (`agents/tester.py`): Generates pytest suites per source file, writes them, runs pytest via `PythonRunner`.
- **ReviewerAgent** (`agents/reviewer.py`): Dual review — LLM semantic analysis + pylint subprocess. Parses both into `FeedbackItem` objects.
- **ValidatorAgent** (`agents/validator.py`): No LLM calls. Aggregates issues from tester/reviewer, checks coverage and pylint thresholds from config, sets final pass/fail.

### Dependency injection

All agents accept an optional `llm: BaseLLMClient` parameter in `__init__`. `WorkflowOrchestrator` accepts optional agent instances. To test without API calls, pass a mock:

```python
mock_llm = MagicMock()
mock_llm.generate.return_value = '{"files": [{"path": "main.py", "source_code": "x = 1"}]}'
coder = CoderAgent(llm=mock_llm)
orchestrator = WorkflowOrchestrator(coder=coder, tester=TesterAgent(llm=mock_llm, ...))
```

### Project mode

When `context.is_project_mode = True`, the CoderAgent uses `project_generate.txt` prompt to generate multi-file projects. After generation, `FileManager.create_project_structure()` writes files into a proper directory tree, and `FileManager.build_project_tree()` produces a visual tree shown at checkpoints.

### Module boundaries

- `llm/base.py` — abstract `BaseLLMClient` interface; `llm/gemini_client.py` is the concrete implementation
- `exceptions.py` — all custom exceptions inherit from `OrchestratorError`; `LLMError` is used by the LLM layer, `LLMResponseParseError` for JSON parse failures
- `logging_config.py` — `logger` instance used by all agents/tools; Rich panels/tables in `console.py` are separate from logging
- `core/metrics.py` — `collect_file_metrics()` does AST-based analysis (LOC, complexity, function/class counts) plus parses pytest-cov output for per-file coverage
- `core/scaffold.py` — `ProjectScaffold` and `GeneratedFile` data models for project generation
- `reports/html_report.py` — generates a dark-themed HTML dashboard from context metrics
- `tools/file_manager.py` — all file I/O; `create_project_structure()` and `build_project_tree()` for project mode
- `tools/python_runner.py` — runs pytest via Docker (preferred) or local subprocess fallback

### Prompts

Agent prompts are `.txt` files in `src/orchestrator/prompts/`. They support Python `str.format()` kwargs loaded by `CoderAgent._load_prompt()`. The JSON response schema is defined in `CoderAgent.CODE_RESPONSE_SCHEMA`.

### Configuration

`config.py` `Settings` class reads from env vars with defaults. Key thresholds: `MIN_COVERAGE` (80), `MIN_PYLINT_SCORE` (8.0), `MAX_RETRIES` (3), `GUARDRAIL_MODE` (hard_block|soft_block|warn).

## Testing conventions

- `tests/conftest.py` provides fixtures: `mock_llm` (MagicMock returning valid JSON), `sample_context`, `sample_source_code`, `sample_project_source_code`, `temp_dir`
- Integration tests that invoke the full pipeline require stdin (checkpoints) — they fail under pytest capture. Mock the checkpoint methods or use `-s` flag.
- Package is installed from `src/` via `pip install -e .`; `pythonpath = ["src"]` is set in `pyproject.toml` for pytest.

## Branch workflow

- `main` — stable
- `improvement/orchestration` — active development branch
