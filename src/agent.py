import json
from typing import Any, Callable
from src.classifier import (
    CLASSIFIER_SYSTEM_PROMPT,
    ChatDecision,
    parse_classifier_output,
    should_mutate_graph
)
from src.config import RELATE_DB_PATH
from src.tools import (
    find_unblocked_tasks,
    get_project_board,
    get_project_members,
    trace_downstream_impact,
    update_task
)


def handle_chat_message(
    project_id: str,
    sender_name: str,
    message: str,
    llm_fn: Callable[[str, str], str],
    db_path: str = RELATE_DB_PATH,
    min_confidence: float = 0.75
) -> dict[str, Any]:
    board = get_project_board(project_id=project_id, db_path=db_path)
    members = get_project_members(project_id=project_id, db_path=db_path)
    
    context_payload = {
        "project_id": project_id,
        "members": [m["name"] for m in members],
        "tasks": [
            {
                "id": t["id"],
                "title": t["title"],
                "status": t["status"],
                "eta": t["eta"],
                "owner": t["owner"]
            }
            for t in board["tasks"]
        ],
        "sender": sender_name,
        "message": message
    }
    
    raw_response = llm_fn(CLASSIFIER_SYSTEM_PROMPT, json.dumps(context_payload))
    decision: ChatDecision = parse_classifier_output(raw_text=raw_response)
    
    graph_updated = False
    updated_task = None
    downstream_impact: list[dict[str, Any]] = []
    unblocked_tasks: list[dict[str, Any]] = []
    
    if should_mutate_graph(decision=decision, min_confidence=min_confidence):
        assert decision.target_task_id is not None
        updated_task = update_task(
            task_id=decision.target_task_id,
            status=decision.proposed_status,
            eta=decision.proposed_eta,
            db_path=db_path
        )
        graph_updated = "error" not in updated_task
        downstream_impact = trace_downstream_impact(
            task_id=decision.target_task_id,
            db_path=db_path
        )
    elif decision.action == "read_only":
        unblocked_tasks = find_unblocked_tasks(project_id=project_id, db_path=db_path)
        if decision.target_task_id:
            downstream_impact = trace_downstream_impact(
                task_id=decision.target_task_id,
                db_path=db_path
            )
    return {
        "action": decision.action,
        "confidence": decision.confidence,
        "graph_updated": graph_updated,
        "reason": decision.reason,
        "reply": decision.reply,
        "updated_task": updated_task,
        "downstream_impact": downstream_impact,
        "unblocked_tasks": unblocked_tasks
    }
