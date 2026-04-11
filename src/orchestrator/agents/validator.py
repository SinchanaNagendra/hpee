from ..agents.base import BaseAgent
from ..core.context import FeedbackItem, WorkflowContext
from ..config import settings
from ..logging_config import logger


def _extract_failure_summary(output: str, max_lines: int = 15) -> str:
    """Extract only the FAILURES/ERRORS section from pytest output."""
    lines = output.splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.strip().startswith("FAILED") or "FAILURES" in line or "ERRORS" in line or "= FAILURES =" in line:
            start = i
            break
    if start is not None:
        return "\n".join(lines[start:start + max_lines])
    return "\n".join(lines[-max_lines:])


def _is_duplicate(new_desc: str, existing_items: list[FeedbackItem]) -> bool:
    """Check if a feedback item's description overlaps with existing reviewer items."""
    for item in existing_items:
        if item.source == "reviewer":
            if item.description in new_desc or new_desc in item.description:
                return True
    return False


class ValidatorAgent(BaseAgent):
    def __init__(self):
        super().__init__(name="Validator Agent")

    def execute(self, context: WorkflowContext) -> WorkflowContext:
        logger.info("%s running validation checks...", self.name)

        new_items: list[FeedbackItem] = []

        # 1. Test failures → structured feedback
        if not context.test_results.get("passed"):
            test_output = context.test_results.get("output", "No output")
            summary = _extract_failure_summary(test_output)
            new_items.append(FeedbackItem(
                run_id=context.run_id,
                checkpoint="FINAL_REVIEW",
                source="tester",
                severity="critical",
                category="test",
                description=f"Tests failed:\n{summary}",
                location=None,
                action="fix",
                author="validator",
            ))

        # 2. Review issues with MAJOR / CRITICAL → structured feedback
        for issue in context.review_issues:
            if "MAJOR" in issue or "CRITICAL" in issue:
                desc = f"Review flagged issues:\n{issue}"
                if not _is_duplicate(desc, context.feedback_items):
                    new_items.append(FeedbackItem(
                        run_id=context.run_id,
                        checkpoint="FINAL_REVIEW",
                        source="validator",
                        severity="major",
                        category="quality",
                        description=desc,
                        location=None,
                        action="fix",
                        author="validator",
                    ))

        coverage = float(context.test_results.get("coverage_line", context.test_results.get("coverage", 0)))
        if coverage < settings.MIN_COVERAGE:
            new_items.append(FeedbackItem(
                run_id=context.run_id,
                checkpoint="FINAL_REVIEW",
                source="validator",
                severity="major",
                category="test",
                description=f"Coverage below threshold: {coverage:.1f}% < {settings.MIN_COVERAGE:.1f}%",
                action="fix",
                author="validator",
            ))

        pylint_score = float(context.metrics.get("pylint_score", 0))
        if pylint_score < settings.MIN_PYLINT_SCORE:
            new_items.append(FeedbackItem(
                run_id=context.run_id,
                checkpoint="FINAL_REVIEW",
                source="validator",
                severity="major",
                category="style",
                description=f"Pylint score below threshold: {pylint_score:.2f} < {settings.MIN_PYLINT_SCORE:.2f}",
                action="fix",
                author="validator",
            ))

        if new_items:
            context.feedback_items = [
                f for f in context.feedback_items
                if f.source not in ("tester", "validator")
            ]
            context.feedback_items.extend(new_items)
            context.success = False
            logger.info("%s failed — %d issues found.", self.name, len(new_items))
        else:
            context.success = True
            context.current_step = "READY_TO_MERGE"
            logger.info("%s passed.", self.name)

        return context
