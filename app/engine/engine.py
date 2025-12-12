import asyncio
import time
import uuid
import copy
from typing import Optional, Any, Dict, Tuple

from app.engine.models import GraphDefinition, RunRecord
from app.engine.registry import get_node

class WorkflowEngine:
    async def run(self, graph: GraphDefinition, run: RunRecord):
        """
        Executes the workflow graph for a given run record.
        Mutates run record in-place.
        """
        run.status = "RUNNING"
        current_node_name = graph.entrypoint
        
        try:
            for step_count in range(graph.max_steps):
                run.current_node = current_node_name
                
                # 1. Get node function
                node_fn = get_node(current_node_name)
                
                # 2. Capture start time and state before execution
                start_time = time.time()
                state_before = copy.deepcopy(run.state)
                
                # 3. Execute node
                # Check if async
                try:
                    if asyncio.iscoroutinefunction(node_fn):
                        result = await node_fn(run.state)
                    else:
                        result = node_fn(run.state)
                except Exception as e:
                    run.status = "FAILED"
                    run.error = f"Error in node '{current_node_name}': {str(e)}"
                    run.log.append({
                        "step": step_count,
                        "node": current_node_name,
                        "status": "FAILED",
                        "error": str(e),
                        "timestamp": start_time
                    })
                    return

                # 4. Process result
                next_node_name = None
                if result == "__END__":
                    next_node_name = "__END__"
                elif isinstance(result, tuple) and len(result) == 2:
                    # Expect (next_node_name, updated_state) or just next_node_name? 
                    # Prompt says: returns (updated_state, next_node_name) or returns a special terminator "__END__".
                    # Wait, prompt says: "Each node returns (updated_state, next_node_name) or returns a special terminator "__END__"."
                    # BUT also: "Nodes are Python callables that read/modify a shared state (dictionary is fine...)"
                    # AND "Branching & looping are done by node return values: Each node returns (updated_state, next_node_name) or returns a special terminator "__END__"."
                    # AND "Input: code: str... derived... Loop until..."
                    
                    # Correction: Actually prompt says: "Each node returns (updated_state, next_node_name) or returns a special terminator "__END__"."
                    # So I should expect return value to be tuple or string.
                    # HOWEVER, standard graph engines often modify state IN PLACE. 
                    # "Nodes are Python callables that read/modify a shared state (dictionary is fine; Pydantic models are also acceptable)." -> This implies in-place modification is allowed.
                    # Let's standardize on: Node can modify `state` dict in place, OR return new state.
                    # Re-reading prompt strictly: "Each node returns (updated_state, next_node_name) or returns a special terminator "__END__"."
                    # Okay, I will follow that strictly.
                    
                    # Handle return values
                    if isinstance(result, tuple):
                        new_state, explicit_next = result
                        run.state = new_state
                        if explicit_next:
                             next_node_name = explicit_next
                    elif result == "__END__":
                         next_node_name = "__END__"
                    else:
                        # Fallback for nodes that just modify state and return None or just return next_node?
                        # Prompt says "returns (updated_state, next_node_name)... or ... __END__".
                        # Let's assume strict compliance. if they return None, that's weird.
                        # But wait "Engine also supports a default edges mapping; but if a node returns an explicit next_node_name, it takes precedence."
                        # This implies the node MIGHT NOT return a next_node_name (i.e. return None for 2nd elem).
                        pass
                
                # Logic for Next Node
                # If explicit_next was returned, use it.
                # Else look up default edge.
                
                # Let's refine the result handling based on "returns (updated_state, next_node_name) or ... __END__"
                if isinstance(result, tuple):
                    run.state = result[0]
                    next_node_name = result[1]
                elif result == "__END__":
                    next_node_name = "__END__"
                else: 
                     # Maybe the node just modified state and returned nothing? 
                     # Prompt implies return is mandatory. I'll stick to that.
                     pass

                # Calculate stats
                end_time = time.time()
                duration_ms = (end_time - start_time) * 1000
                
                # Calculate changed keys
                changed_keys = []
                for k, v in run.state.items():
                    if k not in state_before or state_before[k] != v:
                        changed_keys.append(k)
                for k in state_before:
                    if k not in run.state:
                        changed_keys.append(k)

                # Determine actual next node
                actual_next = next_node_name
                if not actual_next:
                    # Use default edge
                    actual_next = graph.edges.get(current_node_name)
                
                # Log entry
                run.log.append({
                    "step": step_count,
                    "node": current_node_name,
                    "started_at": start_time,
                    "ended_at": end_time,
                    "duration_ms": duration_ms,
                    "next_node": actual_next,
                    "changed_keys": changed_keys
                })

                # Check if end
                if actual_next == "__END__":
                    run.status = "SUCCEEDED"
                    return
                
                if not actual_next:
                    run.status = "FAILED"
                    run.error = f"No path found from node '{current_node_name}'"
                    return
                    
                # Continue
                current_node_name = actual_next
            
            # If loop finishes without returning
            run.status = "FAILED"
            run.error = "Max steps exceeded (possible infinite loop)"
            
        except Exception as e:
            run.status = "FAILED"
            run.error = f"Workflow execution error: {str(e)}"
