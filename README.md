# Agent Harness

A from-scratch agent harness, built over the course of nine chapters.

## Setup

1. Clone the repo and `cd` into it.
2. Create a virtual environment:
```
   python -m venv .venv
   source .venv/bin/activate   # macOS/Linux
   .venv\Scripts\activate      # Windows
```
3. Install dependencies:
```
   pip install -r requirements.txt
```
4. Copy [.env.example](.env.example) to `.env` and configure:
   - `AZURE_OPENAI_ENDPOINT`: the full Foundry OpenAI v1 endpoint, such as
     `https://YOUR-RESOURCE.services.ai.azure.com/openai/v1`.
   - `AZURE_OPENAI_DEPLOYMENT`: your Chat Completions deployment supporting tools.
   - `AZURE_OPENAI_EMBEDDING_DEPLOYMENT`: your embedding deployment (`ada-002`).
5. Sign in with Azure CLI `az login` or your existing local `az-login.ps1`
   helper (gitignored). Your identity needs **Cognitive Services OpenAI User**
   on the resource. Authentication uses `DefaultAzureCredential`, not API keys.
   In Azure, enable a managed identity and give it the same role.
6. Start Docker Desktop with Linux containers before running the agent.
7. Set `TAVILY_API_KEY` to use web search; its authentication remains separate.

Chat, memory consolidation, indexing, and recall use the same Foundry endpoint
and `https://ai.azure.com/.default` token scope. No API version is needed.
Use the full `/openai/v1` endpoint, not a Foundry project endpoint.
If any Azure setting is present, the endpoint and the deployment required by
the operation must be nonblank; there is no fallback to API keys.
Remove all three Azure settings to use this branch's original OpenAI backend.
Original embedding calls then use `RAG_EMBEDDING_MODEL` and `OPENAI_API_KEY`.

**Rebuild the RAG index when changing embedding models or deployments.**
Vectors from the previous model are not compatible with `ada-002`. Indexing
and recall must always use the same embedding deployment.
Chunking, retrieval, tool logging, web search, memory, and sandbox behavior
are unchanged.

Context compaction uses the configured Foundry chat deployment too. Automatic
threshold detection, manual `/compact`, recent-turn preservation, and history
offloading remain unchanged.

Planning support is preserved: the `update_plan` tool, session-start plan
injection, periodic reminders, and protection against direct plan overwrites
retain this branch's behavior.
Plan reads and writes use UTF-8 explicitly on every platform. Updates write a
temporary file before atomically replacing the plan, so failed writes preserve
the previous tasks, notes, and log.

Ralph's semantic evaluator uses the configured Foundry chat deployment.
Its plan-first check, continuation cap, and fresh-context
restarts remain unchanged. Without Azure settings, the evaluator still uses
`RALPH_EVAL_MODEL` from configuration.

After reviewing a plan, run `/ralph` to authorize its execution, or
`/ralph <instruction>` to supply a specific execution goal. That goal is sent
before the first iteration, preserved across fresh-context restarts, and used
for completion checks instead of the earlier planning-only request.

Subagents use the same Foundry chat deployment and DefaultAzureCredential.
Their isolated contexts, restricted tools, step budgets, shared sandbox, and
execution logs retain this branch's behavior.

Tool-output offload files and the workspace `read`/`write` tools use UTF-8
explicitly, so Unicode output can be saved and retrieved on Windows as well.

## Running

Build (or rebuild) the index, then start the agent:

```
python -m harness.rag_index
python -m harness.agent
```

Index rebuilding replaces the existing collection. Type `quit` or `exit`
to consolidate memory and stop the sandbox.

The main ReAct loop retries replies with no text or tool calls up to two
times, including forced budget summaries. Each retry includes a temporary
system reminder requesting a non-empty response using existing tool results;
the reminder is not saved in conversation history or duplicated across retries.
Completed tool calls are not replayed, and budget-summary retries keep tools
disabled. Retries are logged; persistent empty replies fail with the finish
reason and completion-token count. Refusals, filtered replies, and token-limit
stops with no content fail immediately instead of being retried.

### Debugging in VS Code

Select your virtual environment with **Python: Select Interpreter** and install
the Python and Python Debugger extensions. Choose **Debug Agent Harness** or
**Build RAG Index** and press **F5**. The
[launch configuration](.vscode/launch.json) loads `.env` and uses the integrated
terminal. Docker must be running for the agent.

If you receive a tenant mismatch, sign in with
`az login --tenant <resource-tenant-id>` and select the resource subscription.

Run regression tests without Azure, Docker, or Tavily access:

```
python -m unittest discover -s tests -v
```