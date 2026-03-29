from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class FeedbackItem:
    """A single structured feedback entry tied to a specific code location."""
    source: str = "human"          # "human", "reviewer", "tester", "validator"
    severity: str = "major"        # "critical", "major", "minor", "suggestion"
    description: str = ""
    location: Optional[str] = None # e.g. "calculator.py:L15" or "add_numbers()"
    action: str = "fix"            # "fix", "keep", "rewrite"
    resolved: bool = False


@dataclass
class WorkflowContext:
    # Inputs
    requirements: str = ""
    mode: str = "GENERATE"

    # Pipeline stage tracking
    stage: str = "CODING"  # CODING, TESTING, REVIEWING, VALIDATING, COMPLETE, REJECTED

    # State
    current_step: str = "INIT"

    # Artifacts
    source_code: Dict[str, str] = field(default_factory=dict)
    test_results: Dict = field(default_factory=dict)
    review_issues: List[str] = field(default_factory=list)

    # Code history — snapshots of source_code at each iteration for diffing/rollback
    code_history: List[Dict[str, str]] = field(default_factory=list)

    # Structured HITL feedback (replaces feedback_message)
    feedback_items: List[FeedbackItem] = field(default_factory=list)

    # Legacy compat — kept so existing code doesn't break during transition
    feedback_message: str = ""

    # Retry
    retry_count: int = 0
    max_retries: int = 3

    # Audit log of human decisions
    human_actions: List[Dict] = field(default_factory=list)

    # Status
    success: bool = False
    error_message: Optional[str] = None

    # Runtime metrics (populated by workflow)
    metrics: Dict = field(default_factory=dict)

    # Guardrail warnings for the current iteration
    guardrail_warnings: List[str] = field(default_factory=list)

    def snapshot_code(self):
        """Save current source_code as a historical snapshot."""
        if self.source_code:
            self.code_history.append(dict(self.source_code))

    def previous_code(self) -> Optional[Dict[str, str]]:
        """Return the most recent code snapshot, or None if first iteration."""
        return self.code_history[-1] if self.code_history else None

    def unresolved_feedback(self) -> List[FeedbackItem]:
        """Return feedback items that haven't been resolved yet."""
        return [f for f in self.feedback_items if not f.resolved]

    def add_human_action(self, stage: str, action: str, feedback: str = ""):
        """Record a human decision in the audit log."""
        import time
        self.human_actions.append({
            "stage": stage,
            "action": action,
            "feedback": feedback,
            "timestamp": time.time(),
            "attempt": self.retry_count + 1,
        })