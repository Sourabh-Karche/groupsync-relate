import shutil
import tempfile
from pathlib import Path

from src.agent import handle_chat_message
from src.config import RELATE_DB_PATH
from src.tools import get_project_board

with tempfile.TemporaryDirectory() as tmp:
    temp_db = str(Path(tmp) / "test_groupsync.rl")
    shutil.copy2(RELATE_DB_PATH, temp_db)

    project_id = "proj_capstone"
    before_board = get_project_board(project_id=project_id, db_path=temp_db)
    print("Initial tasks:", [(t["id"], t["status"], t["eta"]) for t in before_board["tasks"]])

    res_skip = handle_chat_message(
        project_id=project_id,
        sender_name="Devon",
        message="Should we use access + refresh tokens or just short-lived tokens? Also anyone getting coffee?",
        db_path=temp_db,
    )
    print("\n[SKIP]", res_skip["action"], res_skip["confidence"], "updated:", res_skip["graph_updated"])
    print("Reply:", res_skip["reply"])

    res_ro = handle_chat_message(
        project_id=project_id,
        sender_name="Priya",
        message="Which tasks can we start right now without waiting on blockers?",
        db_path=temp_db,
    )
    print("\n[READ_ONLY]", res_ro["action"], "updated:", res_ro["graph_updated"])
    print("Unblocked:", res_ro["unblocked_tasks"])
    print("Reply:", res_ro["reply"])

    res_upd = handle_chat_message(
        project_id=project_id,
        sender_name="Maya",
        message="Just finished the auth middleware and pushed it, moving to In Progress on token rotation with ETA Friday.",
        db_path=temp_db,
    )
    print("\n[UPDATE]", res_upd["action"], res_upd["confidence"], "updated:", res_upd["graph_updated"])
    print("Updated task:", res_upd["updated_task"])
    print("Downstream impact:", res_upd["downstream_impact"])
    print("Reply:", res_upd["reply"])