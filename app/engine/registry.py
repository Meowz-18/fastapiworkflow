from typing import Any, Callable, Dict

# Node Registry
NODE_REGISTRY: Dict[str, Callable[[Dict[str, Any]], Any]] = {}

def register_node(name: str, fn: Callable[[Dict[str, Any]], Any]) -> None:
    NODE_REGISTRY[name] = fn

def get_node(name: str) -> Callable[[Dict[str, Any]], Any]:
    if name not in NODE_REGISTRY:
        raise KeyError(f"Node '{name}' not found in registry.")
    return NODE_REGISTRY[name]

# Tool Registry
# (Often kept separate, but managed similarly)
