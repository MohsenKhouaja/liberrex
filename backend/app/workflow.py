from enum import Enum


class TaskStatus(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


TRANSITIONS = {
    TaskStatus.DRAFT: {"submit": ("Submit", TaskStatus.SUBMITTED)},
    TaskStatus.SUBMITTED: {
        "approve": ("Approve", TaskStatus.APPROVED),
        "reject": ("Reject", TaskStatus.REJECTED),
        "cancel": ("Cancel", TaskStatus.CANCELLED),
    },
}
