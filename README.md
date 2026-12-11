# GroupSync

**GroupSync** is a peer-focused project coordination workspace for student teams, powered by **Relate by Neo4j** (embedded single-file graph database) and a local **Ollama (`llama3.2`)** AI assistant.

Instead of forcing teammates to manually update Kanban tickets after every chat message—or letting an LLM freely mutate project state—GroupSync separates **deterministic graph state** from **probabilistic language classification**:

1. **Relate Graph Store (`data/groupsync.rl`):** Stores projects, student members, sprints, tasks, and `[:BLOCKS]` dependency edges locally in a single embedded `.rl` file queried via Cypher.
2. **Local LLM Classifier (`llama3.2` via Ollama):** Evaluates each teammate chat message into a strict Pydantic-validated `ChatDecision` (`skip`, `read_only`, or `update`) with a confidence score and reason.
3. **Deterministic Graph Guardrails:** Casual chatter (`skip`) and questions (`read_only`) never touch the graph. Only high-confidence (`>= 0.75`) status/ETA updates (`update`) mutate `data/groupsync.rl`, automatically traversing `[:BLOCKS]` edges to surface downstream teammate impacts.

---

## How GroupSync Uses Relate

- **Embedded Single-File Mode:** GroupSync opens `data/groupsync.rl` directly inside Python with zero external database server, Docker container, or cloud setup required.
- **Why a Graph Fits:** Student project blockers are inherently relational—when one task slips or finishes, `[:BLOCKS]` traversal immediately reveals which downstream tasks and teammates are affected.
- **Graph Schema:**
  - **Nodes:**
    - `(:Project {id, name, description})`
    - `(:Member {id, name, role})`
    - `(:Sprint {id, name, goal})`
    - `(:Task {id, title, status, eta})`
  - **Relationships:**
    - `(:Member)-[:BELONGS_TO]->(:Project)`
    - `(:Sprint)-[:PART_OF]->(:Project)`
    - `(:Task)-[:IN_SPRINT]->(:Sprint)`
    - `(:Member)-[:OWNS]->(:Task)`
    - `(:Task)-[:BLOCKS]->(:Task)`

---

## Project Structure

```text
groupsync/
├── app.py                  # Streamlit workspace (teammate switcher, chat UI, AI cards, Sprint Board)
├── data/
│   └── groupsync.rl        # Embedded Relate single-file graph database
├── src/
│   ├── config.py           # Database path, Ollama endpoint/model config, confidence thresholds
│   ├── db.py               # Relate embedded connection & Cypher execution helpers
│   ├── schema.py           # Graph constraints/indexes and schema initialization
│   ├── seed.py             # Deterministic demo dataset seeder
│   ├── tools.py            # Cypher queries (board view, task updates, downstream [:BLOCKS] impact)
│   ├── classifier.py       # System prompt & Pydantic ChatDecision parser
│   └── agent.py            # Orchestration pipeline & deterministic graph-mutation gate
├── tests/
│   └── test_agent_e2e.py   # End-to-end tests for skip, read_only, and update flows
├── requirements.txt
└── LICENSE
```

---

## Setup & Run Instructions

### Prerequisites
- **Python 3.10+**
- **[Ollama](https://ollama.com/download)** installed and running locally (`http://localhost:11434`) with `llama3.2` pulled:
  ```bash
  ollama pull llama3.2
  ```

### 1. Clone and Create a Virtual Environment
```bash
git clone https://github.com/Sourabh-Karche/groupsync-relate.git
cd groupsync-relate

python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Seed the Relate Graph Database
Initialize the schema and populate a clean demo workspace in `data/groupsync.rl`:
```bash
python -m src.seed
```

### 4. Run Automated Tests
Verify `skip`, `read_only`, and `update` classification and graph guardrails:
```bash
python -m tests.test_agent_e2e
```

### 5. Launch the Streamlit Workspace
```bash
python -m streamlit run app.py
```
Open the local URL printed by Streamlit (typically `http://localhost:8501`).

---

## Try These Demo Prompts in the Chat UI

Switch between teammates in the sidebar (**Priya**, **Devon**, **Maya**, **Jordan**) and try:

1. **`skip` (Casual Chat — No Graph Mutation):**
   > *"Hey team, grabbing coffee before our 4pm sync!"*
2. **`read_only` (Task Lookup — Filtered Graph Read, No Mutation):**
   > *"Please list all my tasks"*
3. **`update` (Status / ETA Change — Mutates Relate Graph + Traces `[:BLOCKS]` Impact):**
   > *"I finished Backend API Endpoints (`t_api`) today!"*

---

## Tools & AI Disclosure

- **Database:** Relate by Neo4j (embedded single-file `.rl` storage + Cypher queries)
- **Local LLM Inference:** Ollama running `llama3.2` locally (no paid external LLM API keys required)
- **Framework & Validation:** Python, Streamlit, Pydantic v2, pytest
- **Development Note:** AI coding assistance was used during development for scaffolding, prompt iteration, and test structuring; all architecture, Cypher queries, guardrails, and integration were reviewed and verified by the author.