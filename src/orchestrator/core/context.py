from dataclasses import dataclass, field
from typing import Dict, List, Optional

@dataclass
class WorkflowContext:
    # Inputs
    requirements: str = ""
    mode: str = "GENERATE"
    
    # State
    current_step: str = "INIT"
    
    # Artifacts
    source_code: Dict[str, str] = field(default_factory=dict)
    test_results: Dict = field(default_factory=dict)
    review_issues: List[str] = field(default_factory=list)
    
    # HITL / Feedback Loop
    feedback_message: str = ""
    retry_count: int = 0
    max_retries: int = 2
    
    # Status
    success: bool = False
    error_message: Optional[str] = None