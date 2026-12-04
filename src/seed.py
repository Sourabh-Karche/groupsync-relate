from src.config import RELATE_DB_PATH
from src.db import execute_write

def seed_database(db_path: str = RELATE_DB_PATH) -> None:
    dummy_students(db_path=db_path)
    dummy_projects(db_path=db_path)
    dummy_memberships(db_path=db_path)
    dummy_sprints(db_path=db_path)
    dummy_tasks(db_path=db_path)
    dummy_blockers(db_path=db_path)
    
        
def dummy_students(db_path: str) -> None:
    students = [
            {"id": "st_maya", "name": "Maya", "focus_area": "Backend & Auth"},
            {"id": "st_devon", "name": "Devon", "focus_area": "Frontend UI"},
            {"id": "st_priya", "name": "Priya", "focus_area": "API & Integration"},
            {"id": "st_liam", "name": "Liam", "focus_area": "Data & Pipelines"}
    ]
        
    for student in students:
        execute_write(
            """
            MERGE (s: Student {id: $id})
            SET s.name = $name, s.focus_area = $focus_area
            """,
            student, db_path=db_path
        )
    
def dummy_projects(db_path: str) -> None:
    projects = [
        {
            "id": "proj_capstone",
            "name": "capstone-auth-api",
            "description": "Authentication service, protected endpoints, and login UI",
        },
        {
            "id": "proj_graph_ui",
            "name": "hackathon-graph-ui",
            "description": "Interactive dependency visualizer and ingestion pipeline",
        },
    ]
    
    for project in projects:
        execute_write(
            """
            MERGE (p: Project {id: $id})
            SET p.name = $name, p.description = $description
            """,
            project, db_path=db_path
        )

def dummy_memberships(db_path: str) -> None:
    memberships = [
        ("st_maya", "proj_capstone"),
        ("st_devon", "proj_capstone"),
        ("st_priya", "proj_capstone"),
        ("st_devon", "proj_graph_ui"),
        ("st_liam", "proj_graph_ui")
    ]
    
    for student_id, project_id in memberships:
        execute_write(
            """
            MATCH (s: Student {id: $student_id}), (p: Project {id: $project_id})
            MERGE (s)-[:MEMBER_OF]->(p)
            """,
            {"student_id": student_id, "project_id": project_id}, db_path=db_path
        )

def dummy_sprints(db_path: str) -> None:
    sprints = [
        {
            "id": "sp_cap_1",
            "project_id": "proj_capstone",
            "name": "Sprint 1 | Schema & Auth",
            "goal": "Database schema, JWT Token flow and core API contract",
            "status": "Active"
        },
        {
            "id": "sp_cap_2",
            "project_id": "proj_capstone",
            "name": "Sprint 2 | Protected Routes & UI",
            "goal": "Database schema, JWT Token flow and core API contract",
            "status": "Planned"
        },
        {
            "id": "sp_ui_1",
            "project_id": "proj_graph_ui",
            "name": "Sprint 1 | Graph Renderer",
            "goal": "Render node-link dependencies and blocker highlights",
            "status": "Active"
        }
    ]
    
    for sprint in sprints:
        execute_write(
            """
            Match (p: Project {id: $project_id})
            MERGE (sp: Sprint {id: $id})
            SET sp.name = $name, sp.goal = $goal, sp.status = $status
            MERGE (sp)-[:IN_PROJECT]->(p)
            """,
            sprint, db_path=db_path
        )

def dummy_tasks(db_path: str) -> None:
    tasks = [
        {
            "id": "t_schema",
            "project_id": "proj_capstone",
            "sprint_id": "sp_cap_1",
            "owner_id": "st_maya",
            "title": "Database Schema & Migrations",
            "status": "Done",
            "priority": "High",
            "eta": "Completed",
            "deliverable_id": "del_sql_schema",
            "deliverable_name": "SQL Schema & Seed Script",
        },
        {
            "id": "t_oauth",
            "project_id": "proj_capstone",
            "sprint_id": "sp_cap_1",
            "owner_id": "st_maya",
            "title": "OAuth Login & Token Refresh",
            "status": "In Progress",
            "priority": "High",
            "eta": "Tomorrow",
            "deliverable_id": "del_auth_mw",
            "deliverable_name": "Auth Middleware & JWT Spec",
        },
        {
            "id": "t_api",
            "project_id": "proj_capstone",
            "sprint_id": "sp_cap_1",
            "owner_id": "st_priya",
            "title": "Protected API Endpoints",
            "status": "Todo",
            "priority": "High",
            "eta": "In 2 days",
            "deliverable_id": "del_rest_api",
            "deliverable_name": "Protected REST Endpoints",
        },
        {
            "id": "t_ui_login",
            "project_id": "proj_capstone",
            "sprint_id": "sp_cap_2",
            "owner_id": "st_devon",
            "title": "Login & Session UI",
            "status": "Todo",
            "priority": "Medium",
            "eta": "Next sprint",
            "deliverable_id": "del_login_ui",
            "deliverable_name": "Frontend Auth Views",
        },
        {
            "id": "t_graph_viz",
            "project_id": "proj_graph_ui",
            "sprint_id": "sp_ui_1",
            "owner_id": "st_devon",
            "title": "Blocker Chain Graph View",
            "status": "In Progress",
            "priority": "High",
            "eta": "Today",
            "deliverable_id": "del_graph_comp",
            "deliverable_name": "Interactive Dependency Graph",
        },
        {
            "id": "t_ingest",
            "project_id": "proj_graph_ui",
            "sprint_id": "sp_ui_1",
            "owner_id": "st_liam",
            "title": "Commit & Issue Graph Loader",
            "status": "Todo",
            "priority": "Medium",
            "eta": "In 2 days",
            "deliverable_id": "del_loader",
            "deliverable_name": "Graph Ingestion Script",
        }
    ]
    
    for task in tasks:
        execute_write(
            """
            Match (p: Project {id: $project_id}),
                  (sp: Sprint {id: $sprint_id}),
                  (st: Student {id: $owner_id})
            MERGE (t: Task {id: $id})
            SET t.title = $title, t.status = $status,
                t.priority = $priority, t.eta = $eta
            MERGE (t)-[:IN_PROJECT]->(p)
            MERGE (t)-[:IN_SPRINT]->(sp)
            MERGE (st)-[:OWNS]->(t)
            MERGE (d: Deliverable {id: $deliverable_id})
            SET d.name = $deliverable_name
            MERGE (t)-[:PRODUCES]->(d)
            """,
            task, db_path=db_path
        )

def dummy_blockers(db_path: str) -> None:
    blockers = [
        ("t_oauth", "t_api"),
        ("t_api", "t_ui_login"),
        ("t_graph_viz", "t_ingest")
    ]
    
    for upstream_id, downstream_id in blockers:
        execute_write(
            """
            MATCH (u: Task {id: $upstream_id}), (d: Task {id: $downstream_id})
            MERGE (u)-[:BLOCKS]->(d)
            """,
            {"upstream_id": upstream_id, "downstream_id": downstream_id},
            db_path=db_path
        )

if __name__=="__main__":
    seed_database()
    print(f"SEEDED ${RELATE_DB_PATH} successfully.")
