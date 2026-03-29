from ..agents.base import BaseAgent
from ..core.context import FeedbackItem, WorkflowContext


def _extract_failure_summary(output: str, max_lines: int = 15) -> str:
    """Extract only the FAILURES/ERRORS section from pytest output."""
    lines = output.splitlines()
    # Look for pytest FAILURES or ERRORS header
    start = None
    for i, line in enumerate(lines):
        if line.strip().startswith("FAILED") or "FAILURES" in line or "ERRORS" in line or "= FAILURES =" in line:
            start = i
            break
    if start is not None:
        return "\n".join(lines[start:start + max_lines])
    # Fallback: return last max_lines lines
    return "\n".join(lines[-max_lines:])


def _is_duplicate(new_desc: str, existing_items: list[FeedbackItem]) -> bool:
    """Check if a feedback item's description overlaps with existing reviewer items."""
    for item in existing_items:
        if item.source == "reviewer":
            # Check if the core content overlaps
            if item.description in new_desc or new_desc in item.description:
                return True
    return False


class ValidatorAgent(BaseAgent):
    def __init__(self):
        super().__init__(name="Validator Agent")

    def execute(self, context: WorkflowContext) -> WorkflowContext:
        print(f"[{self.name}] Running validation checks...")

        new_items: list[FeedbackItem] = []

        # 1. Test failures → structured feedback (truncated summary)
        if not context.test_results.get("passed"):
            test_output = context.test_results.get("output", "No output")
            summary = _extract_failure_summary(test_output)
            new_items.append(FeedbackItem(
                source="tester",
                severity="critical",
                description=f"Tests failed:\n{summary}",
                location=None,
                action="fix",
            ))

        # 2. Review issues with MAJOR / CRITICAL → structured feedback
        #    Skip if reviewer already created a matching FeedbackItem
        for issue in context.review_issues:
            if "MAJOR" in issue or "CRITICAL" in issue:
                desc = f"Review flagged issues:\n{issue}"
                if not _is_duplicate(desc, context.feedback_items):
                    new_items.append(FeedbackItem(
                        source="validator",
                        severity="major",
                        description=desc,
                        location=None,
                        action="fix",
                    ))

        if new_items:
            # Merge into context — keep existing unresolved human feedback,
            # but replace old tester/validator items with fresh ones
            context.feedback_items = [
                f for f in context.feedback_items
                if f.source not in ("tester", "validator")
            ]
            context.feedback_items.extend(new_items)
            context.success = False
            # Also set legacy feedback_message for backward compat
            context.feedback_message = "\n".join(i.description for i in new_items)
            print(f"[{self.name}] Failed — {len(new_items)} issues found.")
        else:
            context.success = True
            context.current_step = "READY_TO_MERGE"
            print(f"[{self.name}] Passed.")

        return context