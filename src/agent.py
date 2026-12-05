import json
import os
import urllib.error
import urllib.request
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
    llm_fn: Callable[[str, str], str] | None = None,
    db_path: str = RELATE_DB_PATH,
    min_confidence: float = 0.75
) -> dict[str, Any]:
    active_llm = llm_fn or make_llm_fn()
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
                "owner": t["owner_name"]
            }
            for t in board["tasks"]
        ],
        "sender": sender_name,
        "message": message
    }
    
    raw_response = active_llm(CLASSIFIER_SYSTEM_PROMPT, json.dumps(context_payload))
    decision: ChatDecision = parse_classifier_output(raw_text=raw_response)
    
    graph_updated = False
    updated_task = None
    downstream_impact: list[dict[str, Any]] = []
    unblocked_tasks: list[dict[str, Any]] = []
    matching_tasks: list[dict[str, Any]] = []
    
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
        msg_lower = message.lower()
        wants_my_tasks = any(phrase in msg_lower for phrase in ("my tasks", "assigned to me", "for me"))
        mentioned_members = [m["name"] for m in members if m["name"].lower() in msg_lower]
        target_owners = {sender_name} if wants_my_tasks else set(mentioned_members)

        status_filters = []
        if "todo" in msg_lower or "to do" in msg_lower:
            status_filters.append("Todo")
        if "in progress" in msg_lower or "doing" in msg_lower:
            status_filters.append("In Progress")
        if "blocked" in msg_lower:
            status_filters.append("Blocked")
        if "done" in msg_lower or "completed" in msg_lower:
            status_filters.append("Done")

        if target_owners or status_filters or "task" in msg_lower or "list" in msg_lower:
            matching_tasks = [
                t for t in board["tasks"]
                if (not target_owners or (t.get("owner_name") in target_owners))
                and (not status_filters or (t.get("status") in status_filters))
            ]
    return {
        "action": decision.action,
        "confidence": decision.confidence,
        "graph_updated": graph_updated,
        "reason": decision.reason,
        "reply": decision.reply,
        "updated_task": updated_task,
        "downstream_impact": downstream_impact,
        "unblocked_tasks": unblocked_tasks,
        "matching_tasks": matching_tasks
    }


def make_llm_fn() -> Callable[[str, str], str]:
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    model = os.getenv("OLLAMA_MODEL", "llama3.2")
    
    def _call_ollama(system_prompt: str, user_prompt: str) -> str:
        payload = {
            "model": model,
            "system": system_prompt,
            "prompt": user_prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.1}
        }
        req = urllib.request.Request(
            f"{base_url}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return body.get("response", "").strip()
        except urllib.error.URLError as excp:
            raise RuntimeError(
                f"Could not reach Ollama at {base_url} (model={model}). Please check if Ollama is running." 
            ) from excp
        
    return _call_ollama
    