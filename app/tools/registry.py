from typing import Any, Callable, Dict

TOOL_REGISTRY: Dict[str, Callable[..., Any]] = {}

def register_tool(name: str, fn: Callable[..., Any]) -> None:
    TOOL_REGISTRY[name] = fn

def get_tool(name: str) -> Callable[..., Any]:
    if name not in TOOL_REGISTRY:
        raise KeyError(f"Tool '{name}' not found in registry.")
    return TOOL_REGISTRY[name]
