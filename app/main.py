import asyncio
import uuid
from typing import Dict
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import ValidationError

from app.engine.models import (
    GraphCreateRequest, GraphCreateResponse,
    GraphRunRequest, GraphRunResponse,
    RunStateResponse,
    GraphDefinition, RunRecord
)
from app.engine.engine import WorkflowEngine
from app.engine.registry import NODE_REGISTRY
from app.tools.registry import register_tool
from app.tools.code_tools import detect_code_smells
from app.workflows.code_review import register_workflow_nodes

# --- In-Memory Stores ---
GRAPH_STORE: Dict[str, GraphDefinition] = {}
RUN_STORE: Dict[str, RunRecord] = {}
TASK_STORE: Dict[str, asyncio.Task] = {}

# --- Lifespan & Startup ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Register nodes and tools
    register_tool("detect_code_smells", detect_code_smells)
    register_workflow_nodes()
    yield
    # Shutdown: Cancel running tasks if needed
    for task in TASK_STORE.values():
        if not task.done():
            task.cancel()

app = FastAPI(title="Workflow Engine", lifespan=lifespan)
engine = WorkflowEngine()

# --- Helpers ---

async def run_engine_task(graph: GraphDefinition, run_record: RunRecord):
    try:
        await engine.run(graph, run_record)
    except Exception as e:
        run_record.status = "FAILED"
        run_record.error = str(e)  # Fallback
    finally:
        # Cleanup task reference if desired, or keep for debugging
        # TASK_STORE.pop(run_record.run_id, None) 
        pass

# --- Endpoints ---

@app.post("/graph/create", response_model=GraphCreateResponse)
async def create_graph(request: GraphCreateRequest):
    # Validation
    for node_name in request.nodes:
        if node_name not in NODE_REGISTRY:
             raise HTTPException(status_code=400, detail=f"Node '{node_name}' not found in registry.")
    
    if request.entrypoint not in request.nodes:
        raise HTTPException(status_code=400, detail=f"Entrypoint '{request.entrypoint}' must be in nodes list.")
        
    for src, dst in request.edges.items():
        if src not in request.nodes:
             raise HTTPException(status_code=400, detail=f"Edge source '{src}' not in nodes.")
        if dst not in request.nodes:
             raise HTTPException(status_code=400, detail=f"Edge target '{dst}' not in nodes.")

    graph_id = str(uuid.uuid4())
    graph_def = GraphDefinition(
        id=graph_id,
        name=request.name,
        entrypoint=request.entrypoint,
        nodes=request.nodes,
        edges=request.edges,
        max_steps=request.max_steps
    )
    
    GRAPH_STORE[graph_id] = graph_def
    return GraphCreateResponse(graph_id=graph_id)

@app.post("/graph/run", response_model=GraphRunResponse)
async def run_graph(request: GraphRunRequest):
    if request.graph_id not in GRAPH_STORE:
        raise HTTPException(status_code=404, detail="Graph not found")
        
    graph = GRAPH_STORE[request.graph_id]
    
    run_id = str(uuid.uuid4())
    run_record = RunRecord(
        run_id=run_id,
        graph_id=request.graph_id,
        state=request.initial_state,
        status="PENDING"
    )
    
    RUN_STORE[run_id] = run_record
    
    # Create Task
    task = asyncio.create_task(run_engine_task(graph, run_record))
    TASK_STORE[run_id] = task
    
    # Wait for completion (per spec "response includes final state... but task nature allows...")
    # Actually spec says: "Await task completion inside endpoint (so response includes final state + full log), but task nature allows external polling mid-run."
    # Wait, if we await it here, we block. But since it's an asyncio task, other requests (poll) can still be served by the event loop.
    await task
    
    return GraphRunResponse(
        run_id=run_id,
        status=run_record.status,
        final_state=run_record.state,
        log=run_record.log
    )

@app.get("/graph/state/{run_id}", response_model=RunStateResponse)
async def get_run_state(run_id: str):
    if run_id not in RUN_STORE:
        raise HTTPException(status_code=404, detail="Run not found")
        
    run_record = RUN_STORE[run_id]
    
    return RunStateResponse(
        run_id=run_record.run_id,
        status=run_record.status,
        current_node=run_record.current_node,
        state=run_record.state,
        log=run_record.log,
        error=run_record.error
    )

@app.get("/health")
async def health_check():
    return {"status": "ok"}
