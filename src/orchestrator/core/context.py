# src/orchestrator/core/context.py
from dataclasses import dataclass, field
from typing import Dict, List, Optional

@dataclass
class WorkflowContext:
    # Inputs
    requirements: str = ""
    mode: str = "GENERATE"  # GENERATE, VALIDATE, HYBRID
    
    # State
    current_step: str = "INIT"
    
    # Artifacts
    source_code: Dict[str, str] = field(default_factory=dict)  # {filename: code}
    
    # Status
    success: bool = False
    error_message: Optional[str] = None
    
    def to_dict(self):
        return self.__dict__