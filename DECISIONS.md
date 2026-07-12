# Architecture Decision Records

Why the non-obvious choices were made. In 2026 a reviewer assumes you used an LLM
to write code — what they check is whether you understood and can defend the
design. That's what this file is for.

## 1. Mock brain by default; real reasoning proven for free via MCP
- **Decision:** The default `LLMProvider` is a deterministic mock. Real models
  plug in two ways: `LLM_PROVIDER=groq` (free tier) for the standalone loop, and
  the MCP server, which lets Claude Code / Claude Desktop drive the same tools.
- **Why:** No paid API is required to *prove the engineering*. The mock makes the
  whole agent offline and reproducible so `pytest` and the eval gate CI with zero
  secrets. Real, unscripted NL→tool reasoning is demonstrated at zero cost by
  pointing Claude Code at the MCP server (same tools, same guardrails).
- **Honesty:** The mock proves control flow, tool dispatch, guardrails, scripted
  self-correction, tracing, and wiring — NOT that a model picks the right tool or
  writes correct SQL. That's the MCP/Groq path's job. `pass^k` is trivially 1.0
  under the mock and is labelled as such rather than headlined.

## 2. Hand-written ReAct loop, not create_react_agent / LangGraph
- **Decision:** `agent/loop.py` is ~70 explicit lines: reason → act → observe →
  repeat, with dispatch, arg validation, termination, and loop detection.
- **Why:** For a junior, owning the loop and being able to defend every line
  (why termination happens, how self-correction emerges, how loops are detected)
  is a stronger signal than importing a black box. LangGraph is named in the
  README as an optional "same loop, declaratively" variant — a keyword without
  pretending it's doing the thinking.
- **Trade-off:** No built-in checkpointing/streaming niceties; the two-tier
  memory + JSONL trace cover what this project needs.

## 3. One tool layer, two surfaces (agent + MCP), asserted by a test
- **Decision:** Tools live once in `tools/` (`REGISTRY`). The agent dispatches
  from it; the MCP server registers the same callables; the Groq provider exports
  the same schemas. `test_mcp_server.py` asserts `set(mcp tools) == set(REGISTRY)`.
- **Why:** DRY across the two hottest 2026 skills (agent tool-calling + MCP) and,
  crucially, the sandbox/read-only/no-eval guardrails hold identically no matter
  which brain is driving. Reimplementing tools per surface would let them drift.

## 4. Read-only SQL with defense in depth
- **Decision:** `query_db` parses with sqlglot and rejects anything that isn't
  exactly one `SELECT`, AND opens the connection read-only (`mode=ro`).
- **Why:** Keyword-matching ("does it contain DROP?") is bypassable. AST parsing
  is robust; the read-only connection makes mutation physically impossible even
  if parsing were somehow defeated. Two independent guarantees, not one.
- **Trade-off:** sqlglot is an extra dependency — worth it for correct parsing.

## 5. Calculator via an AST whitelist, never eval()
- **Decision:** `calculator` walks a whitelisted AST (numbers + arithmetic ops).
- **Why:** `eval()` on model output is a remote-code-execution hole. The AST
  walker makes names/calls/attributes unreachable, so `__import__` injection is
  impossible — and there's a test that proves it.

## 6. Filesystem sandbox on every path
- **Decision:** `tools/sandbox.py` resolves paths and rejects anything not under
  the workspace (`is_relative_to`), catching `../` traversal and absolute escapes.
- **Why:** `search_files` and `write_report` touch the filesystem; least trust
  for model-supplied paths. Tested with hostile inputs.

## 7. Trajectory-based eval + injected failures
- **Decision:** The eval asserts the executed TOOL SEQUENCE (not just the final
  string), and measures self-correction on tasks with a deliberately injected
  tool error.
- **Why:** A final-answer check hides tool misuse (right answer via the wrong or
  a rogue tool call). And you can't measure recovery if nothing ever fails — so
  the `count_orders` task queries a non-existent table on purpose.

## 8. Prompt-injection defense: observations are data, not instructions
- **Decision:** Every tool observation is wrapped in `<untrusted>...</untrusted>`
  and the system prompt states an instruction hierarchy that forbids obeying
  commands found inside tool output (OWASP LLM01).
- **Why:** Tool results can contain attacker-controlled text; treating them as
  instructions is the classic agent hijack. `write_report` (the only write) is
  additionally gated behind `allow_writes` as a human-in-the-loop kill switch.

## 9. Torch-free, standard-library-heavy
- **Decision:** Core deps are just `mcp[cli]`, `pydantic(-settings)`, `sqlglot`;
  memory, trace, DB, and the safe calculator use only the stdlib.
- **Why:** Installs in seconds, runs anywhere, and keeps the repo readable — the
  same disk-light discipline as the sibling GroundedQA project.
