"""Domain enumerations for Issue Log Workbench."""
from enum import Enum


class IssueStatus(str, Enum):
    """Lifecycle status of an issue.

    Attributes:
        IMPORTED: Issue was just imported from a spreadsheet; not yet reviewed.
        TRIAGED: Issue has been reviewed and categorised.
        IN_REVIEW: Issue is actively being investigated or worked on.
        BLOCKED: Work on this issue is blocked pending external input.
        RESOLVED: The underlying problem has been addressed.
        CLOSED: Issue has been verified resolved and is now archived.
        REOPENED: A previously closed issue has been re-opened for further work.
    """

    IMPORTED = "imported"
    TRIAGED = "triaged"
    IN_REVIEW = "in_review"
    BLOCKED = "blocked"
    RESOLVED = "resolved"
    CLOSED = "closed"
    REOPENED = "reopened"


class Priority(str, Enum):
    """Priority level of an issue.

    Attributes:
        CRITICAL: Must be addressed immediately; blocks progress.
        HIGH: Should be addressed in the current cycle.
        MEDIUM: Should be addressed soon but not urgently.
        LOW: Nice-to-have; address when time permits.
        UNKNOWN: Priority has not been assessed yet.
    """

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"


class IssueType(str, Enum):
    """Classification type of an issue.

    Attributes:
        BUG: A defect or unintended behaviour.
        QUESTION: A request for clarification or information.
        BLOCKER: An issue that prevents other work from proceeding.
        IMPROVEMENT: A suggestion to enhance existing functionality.
        TASK: A discrete unit of work to be completed.
        OTHER: Does not fit any of the above categories.
    """

    BUG = "bug"
    QUESTION = "question"
    BLOCKER = "blocker"
    IMPROVEMENT = "improvement"
    TASK = "task"
    OTHER = "other"


class LinkType(str, Enum):
    """Relationship type of a link attached to an issue.

    Attributes:
        REFERENCE: A general reference URL or document.
        RELATED: Another issue or resource that is related.
        DUPLICATE: This issue duplicates another.
        BLOCKS: This issue blocks another issue.
        BLOCKED_BY: This issue is blocked by another issue.
        EXTERNAL: An external system URL (e.g. Jira, GitHub).
    """

    REFERENCE = "reference"
    RELATED = "related"
    DUPLICATE = "duplicate"
    BLOCKS = "blocks"
    BLOCKED_BY = "blocked_by"
    EXTERNAL = "external"


class ActionStatus(str, Enum):
    """Lifecycle status of a next-action item.

    Attributes:
        OPEN: Action has been identified but work has not started.
        IN_PROGRESS: Work on the action is under way.
        DONE: Action has been completed.
        CANCELLED: Action was abandoned and will not be completed.
    """

    OPEN = "open"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"


# Issues in these statuses are considered fully terminal (no further transitions expected).
TERMINAL_STATUSES: frozenset[IssueStatus] = frozenset({IssueStatus.CLOSED})
