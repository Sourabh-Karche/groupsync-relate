import json
from typing import Literal
from pydantic import BaseModel, Field


class ChatDecision(BaseModel):
    action: Literal["update", "read_only", "skip"]
    confidence: float = Field(ge=0.0, le=1.0)
    target_task_id: str | None = None
    proposed_status: Literal["Todo", "In Progress", "Blocked", "Done"] | None = None
    proposed_eta: str | None = None
    reply: str
    reason: str
    

CLASSIFIER_SYSTEM_PROMPT = """
    You are the intent classifier for GroupSync, a peer project coordination assistant for student teams.
    Given a project's current tasks, the speaker, and a group-chat message, return ONLY valid JSON matching:
    {
    "action": "update" | "read_only" | "skip",
    "confidence": 0.0 to 1.0,
    "target_task_id": "<task id from provided tasks or null>",
    "proposed_status": "Todo" | "In Progress" | "Blocked" | "Done" | null,
    "proposed_eta": "<new eta string or null>",
    "reply": "<concise teammate-friendly response>",
    "reason": "<brief explanation of why this action was chosen>"
    }

    Rules:
    1. "update": Use ONLY when the speaker reports an actual state/progress change (finished, started, blocked, delayed, new ETA). Match target_task_id to an exact task id from the project's tasks.
    2. "read_only": Use when the speaker asks about blockers, task status, owners, what can be started next, or asks a "what if" dependency question without changing state.
    3. "skip": Use when teammates are discussing options/architecture ("should we use JWT or sessions?"), brainstorming, speaking vaguely ("maybe I'll check later"), or chatting casually. When action is "skip", set target_task_id, proposed_status, and proposed_eta to null, and keep confidence low (< 0.75) or action="skip".
    """
    

def should_mutate_graph(decision: ChatDecision, min_confidence: float = 0.75) -> bool:
    return (
        decision.action == "update"
        and decision.confidence >= min_confidence
        and decision.target_task_id is not None
        and (decision.proposed_status is not None or decision.proposed_eta is not None)
    )


def parse_classifier_output(raw_text: str) -> ChatDecision:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = [line for line in cleaned.splitlines() if not line.strip().startswith("```")]
        cleaned = "\n".join(lines).strip()
    data = json.loads(cleaned)
    
    if isinstance(data, dict):
        data.setdefault("reply", "Updated the project graph based on your message.")
        data.setdefault("reason", "Classified from chat message.")
        data.setdefault("confidence", 0.5)
        
        for field in ("target_task_id", "proposed_status", "proposed_eta"):
            if field in data:
                data[field] = _clean_nullable_str(data[field])
        
        if data.get("action") == "skip":
            data["target_task_id"] = None
            data["proposed_status"] = None
            data["proposed_eta"] = None
    
    return ChatDecision.model_validate(data)

def _clean_nullable_str(val: object) -> str | None:
    if val is None:
        return None
    if isinstance(val, str):
        cleaned = val.strip()
        if cleaned.lower() in {"", "null", "none", "n/a"}:
            return None
        return cleaned
    return str(val)

