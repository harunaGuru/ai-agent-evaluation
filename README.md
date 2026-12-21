# ai-agent-evaluation


`ai-agent-evaluation` is a Python project for building and evaluating a conversational refund-support agent. The agent uses LangChain and LangGraph tools to validate a customer username, retrieve purchase history, calculate 30-day refund eligibility, and create a simulated refund ticket. DeepEval evaluates the agent's tool calls, tool arguments, answer correctness, task completion, planning, plan adherence, and step efficiency.

The project is a local demonstration:

- Purchase records are stored in an in-memory Python dictionary.
- Ticket creation generates a reference ID but does not call a payment provider.
- Conversation state is stored in memory.
- Agent and evaluation model calls use Google Gemini.

## What the agent does

The agent supports three request types.

### Purchase-history inquiries

- Validates the supplied username.
- Retrieves the customer's recorded purchases.
- Returns item names, prices, and purchase dates.
- Does not create a refund ticket.

### Refund-eligibility inquiries

- Validates the username.
- Finds the requested purchases.
- Checks each item against the 30-day refund window.
- Reports eligible and ineligible items, reasons, and the total eligible amount.
- Does not create a ticket unless the customer subsequently makes an explicit refund request.

### Explicit refund requests

- Validates the username and retrieves purchase history.
- Calculates eligibility for the requested items.
- Creates a refund ticket only for eligible items.
- Uses the eligible total returned by the calculation tool.
- Ends the conversation after successful ticket creation.

The agent must not create tickets for informational inquiries, include unpurchased or ineligible items in a refund, or claim that payment has been processed.

## Architecture

```text
User message
    |
    v
LangChain agent (create_agent)
    |
    +-- user_purchase_history
    +-- get_todays_date
    +-- calculate_refund
    +-- issue_refund_ticket
    |
    v
Structured Answer (answer + conversation state)
```

Main components:

- [`src/ai_eval/agent.py`](src/ai_eval/agent.py) - creates the LangChain agent, manages conversation turns, and exposes `get_agent_response()`.
- [`src/ai_eval/model.py`](src/ai_eval/model.py) - initializes the Gemini chat model used by the agent.
- [`src/ai_eval/prompt.py`](src/ai_eval/prompt.py) - defines the refund-support policy and tool-use rules.
- [`src/ai_eval/tools.py`](src/ai_eval/tools.py) - implements the four agent tools.
- [`src/ai_eval/object.py`](src/ai_eval/object.py) - defines the structured `Answer` and `PurchaseItem` models.
- [`src/ai_eval/data.py`](src/ai_eval/data.py) - contains the in-memory purchase data for 30 demo users.
- [`src/ai_eval/rate_limiter.py`](src/ai_eval/rate_limiter.py) - defines an in-memory Gemini rate limiter.
- [`src/ai_eval/evaluate/`](src/ai_eval/evaluate/) - contains the evaluation dataset and evaluation scripts.

## Agent tools

### `user_purchase_history`

Validates a username and returns that user's purchase history. Invalid usernames receive an error response without exposing purchase data.

### `get_todays_date`

Returns the machine's current date in `YYYY-MM-DD` format.

### `calculate_refund`

Accepts a username and a list of `PurchaseItem` objects. It:

- Validates the username.
- Normalizes item names by ignoring case, whitespace, underscores, and hyphens.
- Matches requested names against the user's recorded purchases.
- Marks future-dated purchases as invalid.
- Marks purchases older than 30 days as outside the refund window.
- Adds eligible prices to `total_refund`.
- Returns eligible items, ineligible items, and the calculation date.

The calculation uses `datetime.date.today()` inside the tool. It does not rely on the date returned by the agent's date tool.

### `issue_refund_ticket`

Validates the username and creates a simulated ticket reference in the form `REF-XXXXXXXX`. It returns the ticket ID, username, and requested amount. It does not persist the ticket or process a payment.

## Structured responses and conversation state

The agent is configured with `response_format=Answer`. The response contains:

- `answer` - the customer-facing response.
- `conversation` - whether the conversation should continue.

The agent uses LangGraph's `InMemorySaver` checkpointer. A fresh thread ID is supplied for each independent invocation. The interactive helper uses a recursion limit of 12 and allows up to 10 conversation turns.

## Demo purchase data

The project includes demo records for `user001` through `user030`. Usernames and item names are intentionally simple so they can be used directly in evaluation inputs.

Examples:

- `user001` owns a laptop and mouse.
- `user003` owns a keyboard and monitor.
- `user005` owns a tablet purchased on 2026-11-12.
- `user030` owns a wireless mouse and mouse pad.

The data is static and currently uses 2026 purchase dates. Eligibility therefore changes as the machine's current date advances. For stable evaluation, update the demo data or control the date source.

## Requirements

- Python 3.14 or newer.
- [`uv`](https://docs.astral.sh/uv/) for environment and dependency management.
- A Google Gemini API key.
- Internet access for Gemini API calls and DeepEval model-based metrics.

The package metadata requires Python `>=3.14`, and `.python-version` selects Python 3.14.

## Installation

Run these commands from the repository root.

Synchronize the environment and install dependencies:

```powershell
uv sync
```

Create a local environment file:

```powershell
Copy-Item .env.example .env
```

Add your Gemini API key to `.env`:

```dotenv
GEMINI_API_KEY=your_google_gemini_api_key
```

`.env` is ignored by Git. Do not commit API keys.

## Running the agent

The package command currently invokes a placeholder:

```powershell
uv run ai-eval
```

It calls `ai_eval.main()`, which currently prints `Hello from ai-eval!`.

To use the interactive agent helper:

```powershell
uv run python -c "from ai_eval.agent import get_agent_response; get_agent_response()"
```

The helper accepts follow-up messages until the agent sets `conversation=False`, the user types `exit`, or 10 turns are reached.

For a non-interactive invocation:

```powershell
uv run python -c "from ai_eval.agent import agent; print(agent.invoke({'messages':[{'role':'user','content':'I am user001. Show me my purchase history.'}]}, config={'configurable': {'thread_id': 'demo'}})['structured_response'])"
```

Direct `agent.invoke()` calls should provide a `configurable.thread_id` when the invocation needs to be associated with a conversation.

## Evaluation dataset

[`src/ai_eval/evaluate/datasets.py`](src/ai_eval/evaluate/datasets.py) defines the DeepEval `EvaluationDataset`.

Five goldens are currently active:

1. An explicit refund request for `user001`'s laptop and mouse.
2. An eligibility inquiry for `user003`'s keyboard and monitor.
3. An explicit request for an old tablet owned by `user005`.
4. A mixed explicit request containing one purchased item and one unpurchased item.
5. A purchase-history inquiry for `user001`.

Additional goldens are present but commented out and can be enabled to expand test coverage.

Each golden stores:

- `input` - the customer request.
- `expected_output` - the intended logical answer.
- `expected_tools` - the expected tool names and arguments.

## Evaluation model

[`src/ai_eval/evaluate/eval_model.py`](src/ai_eval/evaluate/eval_model.py) adapts `ChatGoogleGenerativeAI` to DeepEval's `DeepEvalBaseLLM`.

The configured evaluator is `gemini-3.5-flash-lite`, with temperature set to `0`. It supports text generation and structured output through Pydantic schemas.

The in-memory rate limiter is defined in `rate_limiter.py`, but the `rate_limiter` arguments in the agent and evaluator model configurations are currently commented out.

## Evaluation workflows

Run the commands below from the repository root.

### 1. Full evaluation: run the agent and all seven metrics

```powershell
uv run python src/ai_eval/evaluate/eval_all.py
```

This is the main end-to-end evaluation workflow. It:

- Executes the agent for every active golden.
- Runs the four trace metrics through DeepEval's evaluation iterator.
- Builds separate test cases for standard tool evaluation and Argument Correctness.
- Excludes `get_todays_date` from Argument Correctness because that tool legitimately takes no arguments. It remains included in Tool Correctness.
- Runs the three single-turn metrics: Tool Correctness, Argument Correctness, and answer Correctness (`GEval`).
- Pauses between requests to reduce free-tier rate-limit pressure.
- Saves progress and evaluation results as the run proceeds.

The seven metrics are:

1. Task Completion
2. Plan Quality
3. Plan Adherence
4. Step Efficiency
5. Tool Correctness
6. Argument Correctness
7. Answer Correctness (`GEval`)

The outputs are:

```text
src/ai_eval/evaluation_results/eval_all_results.json
src/ai_eval/evaluation_results/eval_all_summary.json
```

The detailed report contains agent executions and per-test metric results, including scores, thresholds, reasons, errors, and verbose logs. The summary contains aggregate average scores, pass rates, and passed/failed counts for each metric.

### 2. Capture agent runs for later evaluation

```powershell
uv run python src/ai_eval/evaluate/run_agent.py
```

This script:

- Executes every active golden.
- Captures structured answers and conversation state.
- Captures actual tool calls and message history.
- Captures DeepEval trace information.
- Writes `evaluation_results/agent_runs.json`.

The output includes a `runs` array. Each run contains the input, expected output, actual output, expected tools, actual tools, messages, and captured trace information.

### 3. Evaluate saved runs with all seven metrics

```powershell
uv run python src/ai_eval/evaluate/eval_saved.py
```

This requires `evaluation_results/agent_runs.json` from `run_agent.py`. It evaluates saved executions without invoking the agent again.

It evaluates:

- Task Completion
- Plan Quality
- Plan Adherence
- Step Efficiency
- Tool Correctness
- Argument Correctness
- Answer Correctness

The saved-run evaluation report is written to:

```text
evaluation_results/evaluation_report.json
```

The report includes per-test metric results and aggregate statistics. The script uses delays between metric requests to reduce rate-limit pressure.

### 4. Run single-turn metrics on saved runs

```powershell
uv run python src/ai_eval/evaluate/single_turn_metrics.py
```

This also requires `evaluation_results/agent_runs.json`. It evaluates:

- `ToolCorrectnessMetric`
- `ArgumentCorrectnessMetric`
- `GEval` for answer correctness

The report is written to:

```text
evaluation_results/single_turn_evaluation_report.json
```

Use this when you only need the three single-turn metrics rather than the full seven-metric evaluation.

### 5. Run individual metric scripts

The following scripts are available for focused debugging:

```powershell
uv run python src/ai_eval/evaluate/answer_correctness.py
uv run python src/ai_eval/evaluate/argument_correctness.py
uv run python src/ai_eval/evaluate/tool_correctness.py
uv run python src/ai_eval/evaluate/task_completion.py
uv run python src/ai_eval/evaluate/step_efficiency.py
uv run python src/ai_eval/evaluate/plan_quality.py
uv run python src/ai_eval/evaluate/plan_adherence.py
```

These scripts run individual metric evaluations and print results to the terminal. They are not the primary full-report workflow.

## Evaluation metrics

| Metric | What it assesses |
| --- | --- |
| Task Completion | Whether the agent fulfilled the user's request and followed the refund policy. |
| Plan Quality | Whether the plan contains the necessary steps. |
| Plan Adherence | Whether execution follows the plan. |
| Step Efficiency | Whether the agent avoided redundant or unnecessary actions. |
| Tool Correctness | Whether the expected tools were called. |
| Argument Correctness | Whether tool arguments are valid and appropriate. |
| Answer Correctness (`GEval`) | Whether the answer logically matches the expected result. |

The four trace metrics use a threshold of `0.8`. The three single-turn metrics use a threshold of `0.9` in the full evaluation workflow.

## Repository layout

```text
ai-eval/
|-- .env.example
|-- .gitignore
|-- .python-version
|-- pyproject.toml
|-- uv.lock
|-- README.md
|-- evaluation_results/
|   |-- agent_runs.json
|   |-- evaluation_report.json
|   `-- single_turn_evaluation_report.json
`-- src/
    `-- ai_eval/
        |-- __init__.py
        |-- agent.py
        |-- data.py
        |-- model.py
        |-- object.py
        |-- prompt.py
        |-- rate_limiter.py
        |-- tools.py
        |-- evaluate/
        |   |-- datasets.py
        |   |-- eval_model.py
        |   |-- run_agent.py
        |   |-- single_turn_metrics.py
        |   |-- eval_saved.py
        |   |-- eval_all.py
        |   |-- answer_correctness.py
        |   |-- argument_correctness.py
        |   |-- tool_correctness.py
        |   |-- task_completion.py
        |   |-- step_efficiency.py
        |   |-- plan_quality.py
        |   `-- plan_adherence.py
        `-- evaluation_results/
            |-- eval_all_results.json
            `-- eval_all_summary.json
```

The repository may also contain `.venv`, which is ignored by Git. Generated evaluation output directories and files may not exist until the corresponding scripts have been run.

## Result artifacts

The main generated result files are:

- `evaluation_results/agent_runs.json` - captured agent executions and traces from `run_agent.py`.
- `evaluation_results/evaluation_report.json` - seven-metric report from `eval_saved.py`.
- `evaluation_results/single_turn_evaluation_report.json` - single-turn metric report.
- `src/ai_eval/evaluation_results/eval_all_results.json` - detailed full-evaluation report from `eval_all.py`.
- `src/ai_eval/evaluation_results/eval_all_summary.json` - aggregate summary from `eval_all.py`.

Generated files are not automatically refreshed when the README or source code changes. Run the relevant evaluation command to regenerate them.

## Operational caveats

- The project requires Python 3.14 and a working Gemini API key.
- Gemini calls can be rate-limited. Evaluation scripts use delays, but the configured in-memory limiter is currently disabled.
- Model-based evaluation scores can vary between runs.
- Demo purchase dates are static. Refund eligibility changes as the machine date advances.
- `issue_refund_ticket` is a simulation. It does not persist ticket state or process payment.
- `InMemorySaver` and the purchase dictionary are process-local.
- The package command (`ai-eval`) is currently a placeholder; use the Python agent helper or evaluation scripts to run the agent.
- `object2.py` is an unused alternate schema.
- The project has several evaluation entry points for different purposes. Use `eval_all.py` for a fresh end-to-end evaluation, or `run_agent.py` followed by `eval_saved.py` when you want to capture executions first and evaluate them later.

## Troubleshooting

### `GEMINI_API_KEY` is missing

Confirm `.env` exists in the repository root and contains a valid key:

```powershell
Test-Path .env
```

Check the variable without displaying the key:

```powershell
(Get-Content .env | Select-String '^GEMINI_API_KEY=').Count -gt 0
```

### The package cannot be imported

Re-run dependency setup:

```powershell
uv sync
```

Then execute scripts through `uv run python` to use the project environment.

### DeepEval reports missing saved runs

Run the capture workflow first:

```powershell
uv run python src/ai_eval/evaluate/run_agent.py
```

Then run `single_turn_metrics.py` or `eval_saved.py`.

### Requests are being throttled

- Increase the delays in the evaluation scripts.
- Reduce concurrent evaluations.
- Enable and configure `gemini_rate_limiter` in the agent and evaluator model modules if appropriate.
- Check the quota and rate limits for your Gemini API project.

### Refund eligibility is unexpected

Check the machine date and the static purchase dates in `data.py`. The agent uses `date.today()`. The 30-day rule is inclusive: purchases more than 30 days old are rejected.

## Development notes

- The project uses `uv_build` as its build backend.
- The package is installed from `src/`.
- `pyproject.toml` defines the console script `ai-eval = "ai_eval:main"`.
- Logging in `tools.py` writes tool calls and refund calculations to the console.
- Evaluation scripts add the source directory to `sys.path` where needed.
- Use `uv run python` for consistent interpreter and dependency resolution.
