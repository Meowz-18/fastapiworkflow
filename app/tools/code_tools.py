from typing import Any, Dict

def detect_code_smells(code: str) -> Dict[str, Any]:
    """
    Simple rule-based tool to detect code smells.
    """
    lines = code.split('\n')
    issues = 0
    details = {
        "debug_prints": 0,
        "long_lines": 0,
        "todos": 0
    }

    for line in lines:
        stripped = line.strip()
        if "print(" in stripped:
            issues += 1
            details["debug_prints"] += 1
        
        if len(line) > 100:
            issues += 1
            details["long_lines"] += 1
            
        if "TODO" in stripped:
            issues += 1
            details["todos"] += 1

    return {"issues": issues, "details": details}
