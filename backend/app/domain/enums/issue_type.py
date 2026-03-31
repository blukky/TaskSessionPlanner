from enum import Enum


class IssueType(str, Enum):
    TASK = "Task"
    STORY = "Story"
    BUG = "Bug"
    SPIKE = "Spike"
    SUB_TASK = "Sub-task"
