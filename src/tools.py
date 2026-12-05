from typing import Any
from src.config import RELATE_DB_PATH
from src.db import execute_write, run_query
from src.schema import SCHEMA


def list_projects(db_path: str = RELATE_DB_PATH) -> list[dict[str, Any]]:
    return run_query (
        """
        MATCH (p: Project)
        RETURN p.id AS id, p.name AS name, p.description AS description
        ORDER BY p.name
        """,
        db_path=db_path, read_only=True
    )
    
def get_project_members(project_id: str, db_path: str = RELATE_DB_PATH) -> list[dict[str, Any]]:
    return run_query (
        """
        MATCH (s: Student)-[:MEMBER_OF]->(p: Project {id: $project_id})
        RETURN s.id AS id, s.name AS name, s.focus_area AS focus_area
        ORDER BY s.name
        """,
        {"project_id": project_id},
        db_path=db_path, read_only=True
    )
    
def get_project_board(project_id: str, sprint_id: str | None = None, db_path: str = RELATE_DB_PATH) -> dict[str, Any]:
    sprints = run_query(
        """
        MATCH (sp: Sprint)-[:IN_PROJECT]->(p: Project {id: $project_id})
        RETURN sp.id AS id, sp.name AS name, sp.goal AS goal, sp.status AS status
        ORDER BY sp.id
        """,
        {"project_id": project_id}, db_path=db_path, read_only=True
    )
    
    if sprint_id:
        tasks = run_query(
            """
            MATCH (t: Task)-[:IN_PROJECT]->(p: Project {id: $project_id}),
                  (t)-[:IN_SPRINT]->(sp: Sprint {id: $sprint_id})
            OPTIONAL MATCH (owner: Student)-[:OWNS]->(t)
            OPTIONAL MATCH (t)-[:PRODUCES]->(d: Deliverable)
            RETURN t.id AS id,
                t.title AS title,
                t.status AS status,
                t.priority AS priority,
                t.eta AS eta,
                sp.id AS sprint_id,
                sp.name AS sprint_name,
                owner.id AS owner_id,
                owner.name AS owner_name,
                d.name AS deliverable
            ORDER BY t.id
            """,
            {"project_id": project_id, "sprint_id": sprint_id},
            db_path=db_path, read_only=True
        )
    else:
        tasks = run_query(
            """
            MATCH (t: Task)-[:IN_PROJECT]->(p: Project {id: $project_id})
            OPTIONAL MATCH (t)-[:IN_SPRINT]->(sp: Sprint)
            OPTIONAL MATCH (owner: Student)-[:OWNS]->(t)
            OPTIONAL MATCH (t)-[:PRODUCES]->(d: Deliverable)
            RETURN t.id AS id,
                t.title AS title,
                t.status AS status,
                t.priority AS priority,
                t.eta AS eta,
                sp.id AS sprint_id,
                sp.name AS sprint_name,
                owner.id AS owner_id,
                owner.name AS owner_name,
                d.name AS deliverable
            ORDER BY t.id
            """,
            {"project_id": project_id},
            db_path=db_path, read_only=True
        )
    
    return {"project_id": project_id, "sprints": sprints, "tasks": tasks}

def update_task(task_id: str, status: str | None = None, eta: str | None = None, db_path: str = RELATE_DB_PATH) -> dict[str, Any]:
    if status is not None and status not in SCHEMA.VALID_STATUTES:
        raise ValueError(f"Invalid Status '{status}'. Expected one of {SCHEMA.VALID_STATUTES}")
    
    execute_write(
        """
        MATCH (t: Task {id: $task_id})
        SET t.status = CASE WHEN $status IS NULL THEN t.status ELSE $status END,
            t.eta = CASE WHEN $eta IS NULL THEN t.eta ELSE $eta END
        """,
        {"task_id": task_id, "status": status, "eta": eta},
        db_path=db_path
    )
    
    rows = run_query(
        """
        MATCH (t: Task {id: $task_id})
        OPTIONAL MATCH (owner: Student)-[:OWNS]->(t)
        RETURN t.id AS id,
            t.title AS title,
            t.status AS status,
            t.priority AS priority,
            t.eta AS eta,
            owner.name AS owner_name
        """,
        {"task_id": task_id}, db_path=db_path, read_only=True
    )
    
    return rows[0] if rows else {"error": f"Task '{task_id}' not found"}

def trace_downstream_impact(task_id: str, db_path: str = RELATE_DB_PATH) -> list[dict[str, Any]]:
    return run_query(
        """
        MATCH (root: Task {id: $task_id})-[:BLOCKS*1..5]->(downstream: Task)
        OPTIONAL MATCH (owner: Student)-[:OWNS]->(downstream)
        OPTIONAL MATCH (downstream)-[:IN_SPRINT]->(sp:Sprint)
        RETURN DISTINCT downstream.id AS id,
            downstream.title AS title,
            downstream.status AS status,
            downstream.eta AS eta,
            owner.name AS owner_name,
            sp.name AS sprint_name
        ORDER BY downstream.id
        """,
        {"task_id": task_id}, db_path=db_path, read_only=True
    )
    
def find_unblocked_tasks(project_id: str, db_path: str = RELATE_DB_PATH) -> list[dict[str, Any]]:
    return run_query(
        """
        MATCH (t: Task {status: 'Todo'})-[:IN_PROJECT]->(p: Project {id: $project_id})
        OPTIONAL MATCH (blocker: Task)-[:BLOCKS]->(t)
        WHERE blocker.status <> 'Done'
        WITH t, count(blocker) AS open_blockers
        WHERE open_blockers = 0
        OPTIONAL MATCH (owner: Student)-[:OWNS]->(t)
        OPTIONAL MATCH (t)-[:IN_SPRINT]->(sp: Sprint)
        RETURN t.id AS id,
            t.title AS title,
            t.status AS status,
            t.priority AS priority,
            t.eta AS eta,
            owner.name AS owner_name,
            sp.name AS sprint_name
        ORDER BY t.id
        """,
        {"project_id": project_id},
        db_path=db_path, read_only=True
    )
