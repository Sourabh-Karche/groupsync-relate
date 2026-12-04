from dataclasses import dataclass

@dataclass(frozen=True)
class GraphSchema:
    # Node labels
    STUDENT: str = "Student"
    PROJECT: str = "Project"
    SPRINT: str = "Sprint"
    TASK: str = "Task"
    DELIVERABLE: str = "Deliverable"
    
    # Relationship types
    MEMBER_OF: str = "MEMBER_OF"
    OWNS: str = "OWNS"
    IN_PROJECT: str = "IN_PROJECT"
    IN_SPRINT: str = "IN_SPRINT"
    BLOCKS: str = "BLOCKS"
    PRODUCES: str = "PRODUCES"
    
    # Task Statues
    VALID_STATUTES: tuple[str, ...] = ("Todo", "In Progress", "Blocked", "Done")
    
SCHEMA = GraphSchema()
