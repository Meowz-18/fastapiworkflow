from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

# --- API Models ---

class GraphCreateRequest(BaseModel):
    name: Optional[str] = None
    entrypoint: str
    nodes: List[str]  # List of node names that must exist in registry
    edges: Dict[str, str] = {} # Default next node for each node
    max_steps: int = 100

class GraphCreateResponse(BaseModel):
    graph_id: str

class GraphRunRequest(BaseModel):
    graph_id: str
    initial_state: Dict[str, Any]

class GraphRunResponse(BaseModel):
    run_id: str
    status: str
    final_state: Dict[str, Any]
    log: List[Dict[str, Any]]

class RunStateResponse(BaseModel):
    run_id: str
    status: str
    current_node: Optional[str] = None
    state: Dict[str, Any]
    log: List[Dict[str, Any]]
    error: Optional[str] = None

# --- Internal Models ---

class GraphDefinition(BaseModel):
    id: str
    name: Optional[str] = None
    entrypoint: str
    nodes: List[str]
    edges: Dict[str, str]
    max_steps: int

class RunRecord(BaseModel):
    run_id: str
    graph_id: str
    status: str = "PENDING"  # PENDING, RUNNING, SUCCEEDED, FAILED
    current_node: Optional[str] = None
    state: Dict[str, Any]
    log: List[Dict[str, Any]] = Field(default_factory=list)
    error: Optional[str] = None
