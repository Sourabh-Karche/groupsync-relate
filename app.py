import streamlit as st

from src.agent import handle_chat_message, make_llm_fn
from src.config import RELATE_DB_PATH
from src.schema import SCHEMA
from src.seed import seed_database
from src.tools import (
    get_project_board,
    get_project_members,
    list_projects,
    update_task
)

st.set_page_config(page_title="GroupSync | Relate Graph Workspace", layout="wide")


def _init_state() -> None:
    if "llm_fn" not in st.session_state:
        st.session_state.llm_fn = make_llm_fn()
        
    projects = list_projects(db_path=RELATE_DB_PATH)
    project_ids = [p["id"] for p in projects]
    
    if "active_project_id" not in st.session_state or st.session_state.active_project_id not in project_ids:
        st.session_state.active_project_id = project_ids[0] if project_ids else "proj_capstone"
        
    members = get_project_members(project_id=st.session_state.active_project_id, db_path=RELATE_DB_PATH)
    member_names = [m["name"] for m in members]
    
    if "active_sender" not in st.session_state or st.session_state.active_sender not in member_names:
        st.session_state.active_sender = member_names[0] if member_names else "Maya"
    
    if "view_mode" not in st.session_state:
        st.session_state.view_mode = "chat"
    
    if "chat_by_project" not in st.session_state:
        st.session_state.chat_by_project = {
            "proj_capstone": [
                {
                    "sender": "Maya",
                    "text": "Database schema & migrations are done; working on OAuth login & token refresh.",
                    "ai_result": None
                },
                {
                    "sender": "Devon",
                    "text": "Should we use short-lived access tokens or refresh rotation? Also who wants coffee later?",
                    "ai_result": {
                        "action": "skip",
                        "confidence": 0.35,
                        "graph_updated": False,
                        "reason": "Design debate and casual coffee chat-no task change.",
                        "reply": "Skipped graph update while you discuss token options and coffee.",
                        "updated_task": None,
                        "downstream_impact": [],
                        "unblocked_tasks": []
                    }
                }
            ],
            "proj_graph_ui": [
                {
                    "sender": "Devon",
                    "text": "Blocker chain graph view is in progress with ETA today",
                    "ai_result": None
                }
            ]
        }
    

def _render_ai_card(ai: dict) -> None:
    action = ai.get("action", "skip")
    conf = ai.get("confidence", 0.0)
    updated = ai.get("graph_updated", False)
    
    badge_map = {
        "update": ("Relate AI | Graph Updated", "success"),
        "read_only": ("Relate AI | Read-Only Graph Query", "info"),
        "skip": ("Relate AI | Skipped (No Graph Change)", "warning")
    }
    label, tone = badge_map.get(action, ("Relate AI", "infor"))
    
    with st.container(border=True):
        top_cols = st.columns([3, 1])
        with top_cols[0]:
            st.markdown(f"**{label}** - `{action}` | confidence `{conf: 2}`")
        with top_cols[1]:
            st.caption("Mutated: Yes" if updated else "Mutated: No")
        
        if ai.get("reply"):
            st.write(ai["reply"])
        if ai.get("reason"):
            st.caption(f"Why: {ai['reason']}")
            
        if action == "update" and ai.get("updated_task"):
            ut = ai["updated_task"]
            st.markdown(
                f"**Updated Task:** `{ut.get('id')}` - {ut.get('title')}"
                f"(**{ut.get('status')}**, ETA: *{ut.get('eta')}*, Owner: *{ut.get('owner_name')}*)"
            )
            
            impacts = ai.get("downstream_impact") or []
            if impacts:
                st.markdown("**Downstream `[:BLOCKS]` Impact:**")
                for item in impacts:
                    st.markdown(
                        f"- `{item.get('id')}` **{item.get('title')}** | Status: `{item.get('status')}` "
                        f"#Owner: *{item.get('owner_name')}* | Sprint: *{item.get('sprint_name')}*"
                    )
        elif action == "read_only":
            unblocked = ai.get("unblocked_tasks") or []
            if unblocked:
                st.markdown("**Unblocked 'Todo' Tasks: **")
                for u in unblocked:
                    st.markdown(
                        f"- `{u.get('id')}` (Status: `{u.get('status')}`, ETA: *{u.get('eta')}*, Owner: *{u.get('owner_name')}*)"
                    )
            impacts = ai.get("downstream_impact") or []
            if impacts:
                st.markdown("**Related Downstream Tasks:**")
                for item in impacts:
                    st.markdown(f"- `{item.get('id')}` **{item.get('title')}** (`{item.get('status')}`)")
            matched = ai.get("matching_tasks") or []
            if matched:
                st.markdown("**Matching Tasks:**")
                for t in matched:
                    st.markdown(
                        f"- `{t.get('id')}` **{t.get('title')}** · Status: `{t.get('status')}` "
                        f"· Owner: *{t.get('owner_name')}* · ETA: *{t.get('eta')}*"
                    )
        

def _render_sidebar(projects: list[dict]) -> None:
    with st.sidebar:
        st.title("GroupSync")
        st.caption("Peer sprint coordination | Relate")
        
        st.subheader("Projects")
        for project in projects:
            pid = project["id"]
            is_selected = pid == st.session_state.active_project_id
            label = f"{'> ' if is_selected else '' }#{project['name']}"
            if st.button(label, key=f"chan_{pid}", use_container_width=True, type="primary" if is_selected else "secondary"):
                st.session_state.active_project_id= pid
                proj_members = get_project_members(project_id=pid, db_path=RELATE_DB_PATH)
                member_names = [m["name"] for m in proj_members]
                
                if st.session_state.active_sender not in member_names and member_names:
                    st.session_state.active_sender = member_names[0]
                    
                st.session_state.chat_by_project.setdefault(pid, [])
                st.rerun()
        
        st.divider()

        project_members = get_project_members(
            project_id=st.session_state.active_project_id,
            db_path=RELATE_DB_PATH
        )
        member_names = [m["name"] for m in project_members]
        focus_by_name = {m["name"]: m["focus_area"] for m in project_members}
        
        st.subheader("Active Teammate")
        if member_names:
            current_idx  = member_names.index(st.session_state.active_sender) if st.session_state.active_sender in member_names else 0
            selected_sender = st.selectbox(
                "Posting as ",
                options=member_names,
                index=current_idx,
                key="sender_select"
            )
            st.session_state.active_sender = selected_sender
            st.caption(f"Focus: {focus_by_name.get(selected_sender, 'Member')}")
            
            st.markdown("**Channel Members**")
            for m in project_members:
                st.markdown(f"- **{m['name']}** | _{m['focus_area']}_")
        
        st.divider()
        if st.button("Reset Demo Graph (Seed)", use_container_width=True):
            seed_database(db_path=RELATE_DB_PATH)
            st.success("Reset graph to clean seeded state.")
            st.rerun()
            

def _render_chat_view(project: dict, members: list[dict], board: dict) -> None:
    active_sprints = [s for s in board["sprints"] if s.get("status") == "Active"]
    sprint_label = active_sprints[0]["name"] if active_sprints else (board["sprints"][0]["name"] if board["sprints"] else "No Sprint")
    member_str = ", ".join(m["name"] for m in members)
    
    hdr_left, hdr_right = st.columns([4, 1])
    with hdr_left:
        st.subheader(f"#{project['name']}")
        st.caption(f"{project['description']} | **Members:** {member_str} | **Sprint:** `{sprint_label}`")
    with hdr_right:
        if st.button("Sprint Board", use_container_width=True, type="primary"):
            st.session_state.view_mode = "board"
            st.rerun()
    
    st.divider()
    
    messages = st.session_state.chat_by_project.setdefault(project["id"], [])
    for msg in messages:
        with st.chat_message("user"):
            st.markdown(f"**{msg['sender']}:** {msg['text']}")
        if msg.get("ai_result"):
            _render_ai_card(msg["ai_result"])
        
    prompt = st.chat_input(f"Message #{project['name']} as {st.session_state.active_sender}...")
    if prompt:
        sender = st.session_state.active_sender
        with st.spinner("Classifying message & querying Relate graph..."):
            ai_out = handle_chat_message(
                project_id=project["id"],
                sender_name=sender,
                message=prompt,
                llm_fn=st.session_state.llm_fn,
                db_path=RELATE_DB_PATH
            )
        messages.append({"sender": sender, "text": prompt, "ai_result": ai_out})
        st.rerun()


def _render_sprint_board_view(project: dict, board: dict) -> None:
    hdr_left, hdr_right = st.columns([4, 1])
    with hdr_left:
        st.subheader(f"Sprint Board | #{project['name']}")
        st.caption(project["description"])
    with hdr_right:
        if st.button("Back to Chat", use_container_width=True):
            st.session_state.view_mode = "chat"
            st.rerun()
    
    sprints = board.get("sprints") or []
    sprint_options = ["All Sprints"] + [s["id"] for s in sprints]
    sprint_names = {"All Sprints": "All Sprints"}
    for s in sprints:
        sprint_names[s["id"]] = f"{s['name']} ({s['status']})"
    
    selected_sprint = st.selectbox(
        "Filter by Sprint",
        options=sprint_options,
        format_func=lambda sid: sprint_names.get(sid, sid)
    )
    
    filtered_board = get_project_board(
        project_id=project["id"],
        sprint_id= None if selected_sprint == "All Sprints" else selected_sprint,
        db_path=RELATE_DB_PATH
    )
    tasks = filtered_board.get("tasks") or []
    
    st.divider()
    
    raw_statuses = SCHEMA.VALID_STATUTES() if callable(SCHEMA.VALID_STATUTES) else SCHEMA.VALID_STATUTES
    statuses = list(raw_statuses)
    cols = st.columns(len(statuses))
    
    for col, status_name in zip(cols, statuses):
        with col:
            st.markdown(f"### {status_name}")
            col_tasks = [t for t in tasks if t.get("status") == status_name]
            if not col_tasks:
                st.caption("No tasks")
            
            for t in col_tasks:
                with st.container(border=True):
                    st.markdown(f"**{t['title']}** (`{t['id']}`)")
                    st.caption(
                        f"Owner: **{t.get('owner_name') or 'Unassigned'}** | Priority: `{t.get('priority')}` | ETA: *{t.get('eta')}"
                    )
                    if t.get("deliverable"):
                        st.caption(f"Deliverable: {t['deliverable']}")
                    if t.get("sprint_name"):
                        st.caption(f"Sprint: {t['sprint_name']}")
                    
                    new_status = st.selectbox(
                        "Status",
                        options=statuses,
                        index=statuses.index(status_name) if status_name in statuses else 0,
                        key=f"status_{project['id']}_{t['id']}"
                    )
                    new_eta = st.text_input(
                        "ETA",
                        value=t.get("eta") or "",
                        key=f"eta_{project['id']}_{t['id']}"
                    )
                    if st.button("Save Ticket", key=f"save_{project['id']}_{t['id']}", use_container_width=True):
                        update_task(
                            task_id=t["id"],
                            status=new_status,
                            eta=new_eta.strip() or None,
                            db_path=RELATE_DB_PATH
                        )
                        st.toast(f"Updated {t['id']} -> {new_status}")
                        st.rerun()
    

def main() -> None:
    _init_state()
    projects = list_projects(db_path=RELATE_DB_PATH)
    
    if not projects:
        st.error("No projects found in Relate store. Run `python -m src.seed`.")
        return
    
    _render_sidebar(projects=projects)
    
    active_proj = next(
        (p for p in projects if p["id"] == st.session_state.active_project_id),
        projects[0]
    )
    members = get_project_members(project_id=active_proj["id"], db_path=RELATE_DB_PATH)
    board = get_project_board(project_id=active_proj["id"], db_path=RELATE_DB_PATH)
    
    if st.session_state.view_mode == "board":
        _render_sprint_board_view(project=active_proj, board=board)
    else:
        _render_chat_view(project=active_proj, members=members, board=board)
        

if __name__ == "__main__":
    main()
    