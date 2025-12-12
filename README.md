# FastAPI Workflow Engine

A minimal, Python-based workflow/graph engine built with FastAPI. It supports defining workflows as graphs of nodes (Python functions) with features like branching, looping, state management, and asynchronous execution.

## Features

*   **Graph Engine**: Nodes are simple Python functions. Edges define flow.
*   **State Management**: Shared dictionary state passed between nodes.
*   **Control Flow**: Support for branching (conditional routing) and looping (max steps safeguard).
*   **Async Support**: Seamlessly handles both synchronous and asynchronous node functions.
*   **Tools Registry**: Extensible system for registering helper tools.
*   **Observability**: Detailed execution logs (steps, timing, state changes).
*   **Simple API**: JSON-based API for creating and running workflows.

## Project Structure

```
app/
  main.py           # FastAPI entrypoint
  engine/           # Core engine logic
    models.py       # Pydantic models
    engine.py       # Execution logic
    registry.py     # Node/Tool registries
  workflows/        # Sample workflows
    code_review.py  # Code review agent
  tools/            # Helper tools
    code_tools.py   # Analysis tools
```

## How to Run

1.  **Create and activate a virtual environment**:
    ```bash
    python -m venv .venv
    # Windows
    .venv\Scripts\activate
    # Linux/Mac
    source .venv/bin/activate
    ```

2.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

3.  **Run the server**:
    ```bash
    uvicorn app.main:app --reload
    ```

## Usage Example

### 1. Create Graph (Code Review)

```bash
curl -X POST "http://127.0.0.1:8000/graph/create" \
-H "Content-Type: application/json" \
-d '{
  "name": "Code Review Agent",
  "entrypoint": "extract_functions",
  "nodes": [
    "extract_functions",
    "check_complexity",
    "detect_issues",
    "suggest_improvements",
    "evaluate_quality"
  ],
  "edges": {
    "extract_functions": "check_complexity",
    "check_complexity": "detect_issues",
    "detect_issues": "suggest_improvements",
    "suggest_improvements": "evaluate_quality"
  },
  "max_steps": 20
}'
```
*Note: The `edges` provided are defaults. The nodes themselves contain logic to loop back or end, which overrides these defaults.*

### 2. Run Workflow

```bash
curl -X POST "http://127.0.0.1:8000/graph/run" \
-H "Content-Type: application/json" \
-d '{
  "graph_id": "<YOUR_GRAPH_ID_FROM_STEP_1>",
  "initial_state": {
    "code": "def hello():\n    print(\"Hello\")\n    if True:\n        print(\"World\")"
  }
}'
```

### 3. Check Status (Mid-run or Post-run)

```bash
curl "http://127.0.0.1:8000/graph/state/<YOUR_RUN_ID>"
```

## Future Improvements

*   **Persistence**: Replace in-memory dictionaries with a database (PostgreSQL/SQLite) for production reliability.
*   **Streaming**: Use WebSockets detailed real-time progress updates.
*   **Better Parsing**: Use AST for code analysis instead of regex.
*   **Cancellation**: Add endpoint to cancel running workflows.
