import asyncio
import re
from typing import Any, Dict, Tuple, List

from app.engine.registry import register_node
from app.tools.registry import get_tool

# --- Node Implementation ---

async def extract_functions(state: Dict[str, Any]) -> Tuple[Dict[str, Any], str]:
    code = state.get("code", "")
    lines = code.split('\n')
    functions = []
    
    current_fn = None
    
    for i, line in enumerate(lines):
        if line.strip().startswith("def "):
            if current_fn:
                current_fn["end_line"] = i
                current_fn["text"] = "\n".join(lines[current_fn["start_line"] - 1 : i])
                functions.append(current_fn)
            
            # Simple name extraction
            match = re.search(r"def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(", line)
            name = match.group(1) if match else "unknown"
            
            current_fn = {
                "name": name,
                "start_line": i + 1,
            }
            
    if current_fn:
         current_fn["end_line"] = len(lines)
         current_fn["text"] = "\n".join(lines[current_fn["start_line"] - 1 :])
         functions.append(current_fn)
         
    state["functions"] = functions
    
    # Init other fields if missing
    if "iteration" not in state:
        state["iteration"] = 0
    if "threshold" not in state:
        state["threshold"] = 0.8
        
    # Introduce small delay for async demo
    await asyncio.sleep(0.05)
        
    return state, "check_complexity"

def check_complexity(state: Dict[str, Any]) -> Tuple[Dict[str, Any], str]:
    functions = state.get("functions", [])
    complexity_map = {}
    keywords = ["if", "for", "while", "and", "or", "elif", "except"]
    
    for fn in functions:
        text = fn.get("text", "")
        # Very naive tokenization
        score = 1
        for kw in keywords:
            score += len(re.findall(r"\b" + kw + r"\b", text))
        complexity_map[fn["name"]] = score
        
    state["complexity"] = complexity_map
    return state, "detect_issues"

def detect_issues(state: Dict[str, Any]) -> Tuple[Dict[str, Any], str]:
    code = state.get("code", "")
    tool = get_tool("detect_code_smells")
    result = tool(code)
    state["issues"] = result
    return state, "suggest_improvements"

def suggest_improvements(state: Dict[str, Any]) -> Tuple[Dict[str, Any], str]:
    suggestions = []
    complexity = state.get("complexity", {})
    issues = state.get("issues", {})
    details = issues.get("details", {})
    
    # Complexity suggestions
    for name, score in complexity.items():
        if score >= 8:
            suggestions.append(f"Function '{name}' is too complex ({score}). Consider breaking it down.")
            
    # Issue suggestions
    if details.get("debug_prints", 0) > 0:
        suggestions.append("Remove debug print statements.")
    if details.get("long_lines", 0) > 0:
        suggestions.append("Wrap long lines (>100 chars).")
    if details.get("todos", 0) > 0:
        suggestions.append("Address TODO comments.")
        
    state["suggestions"] = suggestions
    return state, "evaluate_quality"

def evaluate_quality(state: Dict[str, Any]) -> Tuple[Dict[str, Any], str]:
    issues = state.get("issues", {})
    complexity = state.get("complexity", {})
    
    issues_count = issues.get("issues", 0)
    high_complexity_fn_count = sum(1 for s in complexity.values() if s >= 8)
    
    score = 1.0
    score -= min(0.6, issues_count * 0.05)
    score -= min(0.4, high_complexity_fn_count * 0.1)
    score = max(0.0, score)
    
    state["quality_score"] = score
    state["iteration"] += 1
    
    threshold = state.get("threshold", 0.8)
    
    if score >= threshold:
        return state, "__END__"
    
    if state["iteration"] >= 5:
        state["note"] = "Stopped after max iterations"
        return state, "__END__"
        
    return state, "check_complexity" # Loop back


# --- Registration ---

def register_workflow_nodes():
    register_node("extract_functions", extract_functions)
    register_node("check_complexity", check_complexity)
    register_node("detect_issues", detect_issues)
    register_node("suggest_improvements", suggest_improvements)
    register_node("evaluate_quality", evaluate_quality)
