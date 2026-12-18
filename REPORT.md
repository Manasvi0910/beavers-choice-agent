# Beaver's Choice Paper Company — Multi-Agent System Report

## 1. System Overview

The system is a 4-agent pipeline built with **smolagents**, running on `gpt-4o-mini`
via the Vocareum OpenAI-compatible proxy. It handles the full lifecycle of a
customer request — inventory check, pricing, and sale — through plain-text
input/output only, as required.

**Agents (4 total, under the 5-agent cap):**

| Agent | Type | Responsibility |
|---|---|---|
| **Orchestrator** | `CodeAgent` | Parses the free-text request, resolves item names, delegates to the three workers in sequence, applies the accept/reject decision, composes the single customer-facing reply. |
| **Inventory Agent** | `ToolCallingAgent` | Stock checks, reorder decisions, supplier lead-time estimates, cash/financial health checks. |
| **Quoting Agent** | `ToolCallingAgent` | Catalog pricing with bulk-discount tiers, informed by historical quote data. |
| **Sales Agent** | `ToolCallingAgent` | Final stock re-verification, delivery-feasibility re-confirmation, and transaction booking. |

See `diagram/workflow_diagram.png` for the full visual: agents, their tools, the
starter helper function each tool wraps, and the data flow through the shared
SQLite database.

### Why this architecture

The project brief suggested four roles (orchestrator, inventory, quoting,
sales/fulfillment) — I kept exactly that split rather than using all 5 allowed
agents, because:

- Each agent's responsibility is cleanly non-overlapping: *can we supply it* vs.
  *what should it cost* vs. *do we actually book it*.
- A 5th "finance/reporting" agent would have duplicated the financial-report
  tools already needed by the Inventory Agent as a pre-reorder health check
  (the rubric explicitly allows `get_cash_balance` / `generate_financial_report`
  to live on an existing agent "even if only used for internal health checks").
- Fewer agents means fewer LLM round-trips per customer request, which matters
  given the fixed, shared $5 API budget for the whole Udacity program.

**Orchestrator is a `CodeAgent`, not a `ToolCallingAgent`.** This was a
deliberate fix after testing: a `ToolCallingAgent` orchestrator repeatedly
re-called its own name-resolution tool instead of progressing (see §4,
Limitation 1). `smolagents`' own guidance is to use `CodeAgent` for a manager
that calls other agents, since it can resolve a whole batch (e.g. "look up the
catalog name for every item in this order") in one deterministic Python step
instead of one stochastic tool-call decision per item. Switching fixed the
looping behavior.

### Helper-function coverage

All seven required helper functions from `project_starter.py` are used by at
least one tool:

| Helper function | Used by tool(s) |
|---|---|
| `get_all_inventory` | `check_inventory_snapshot` (Inventory Agent) |
| `get_stock_level` | `check_item_stock` (Inventory), `verify_stock_before_booking` (Sales) |
| `get_supplier_delivery_date` | `estimate_restock_eta` (Inventory), `confirm_delivery_feasible` (Sales) |
| `create_transaction` | `place_reorder` (Inventory), `finalize_sale` (Sales) |
| `get_cash_balance` | `get_cash_on_hand` (Inventory) |
| `generate_financial_report` | `get_financial_health` (Inventory) |
| `search_quote_history` | `find_similar_past_quotes` (Quoting) |

### Beyond the helper functions

Two deterministic, non-LLM tools were added because the starter code has no
equivalent and the business logic needed to be reliable rather than left to
model judgment:

- **`match_catalog_item(description)`** — resolves a customer's free-text
  product description (e.g. "heavy cardstock (white)") to the single exact
  catalog item name (`Cardstock`), using a keyword-priority table (a specific
  finish/type like "glossy" or "cardstock" always outranks a generic size like
  "A4") with a fuzzy-match fallback, or flags items we don't carry
  (`NOT_IN_CATALOG`). This replaced an earlier pure-prompt approach that proved
  unreliable — see Limitation 2.
- **`calculate_quote_total` / `allocate_line_item_price`** — deterministic
  catalog-price + bulk-discount arithmetic (5% ≥100 units, 10% ≥500, 15%
  ≥1000), so pricing is never left to LLM mental math.

### Guardrails baked into the tools themselves

Testing surfaced cases where the LLM's own business-rule reasoning was
unreliable (see §4). Rather than relying solely on prompt compliance, the
following are enforced in code, independent of what the calling agent
believes:

- `finalize_sale` re-checks current stock itself and **refuses** to book if
  insufficient — it cannot be talked into overselling.
- `place_reorder` / `finalize_sale` reject item names not in the catalog and
  non-positive quantities.
- Every date-accepting tool rejects dates outside the business's 2025
  operating window, catching LLM-invented dates before they corrupt the
  transaction timeline (see Limitation 3).

## 2. Evaluation Results

The system was run against all 20 rows of `quote_requests_sample.csv`; full
output is in `test_results.csv`.

- **Cash balance changed on 19 of 20 requests** (well above the ≥3 required) —
  moving from $45,059.70 to a final $44,456.65 after reorders and sales nets
  out.
- **At least 4 requests were fully fulfilled** with every line item booked
  (requests 1, 2, 6, 10), plus roughly a dozen more partially fulfilled
  (some items booked, others rejected) — far above the ≥3 required.
- **Request 15 was rejected in full** (cash balance unchanged from request 14):
  the customer asked for 10,000 sheets of A4 paper (only 272 in stock, far
  short), 5,000 sheets of "A3 colored paper" and 500 reams of "cardboard for
  signage" — neither A3 paper nor cardboard is a product the catalog carries.
  The response named each item and its specific reason. Several other requests
  (3, 4, 5, 7, 8, 9, 12, 13, 14, 16, 17, 18, 19, 20) were *partially* rejected
  with similarly specific, itemized reasons: insufficient stock, a supplier
  restock that would arrive after the customer's stated deadline, or an item
  simply not in the catalog.

**Strengths observed:**
- The system correctly distinguishes *why* an item failed — "not something we
  carry" vs. "insufficient stock" vs. "would arrive after your deadline" — and
  reasons about delivery deadlines using actual lead-time tiers rather than a
  blanket accept/reject.
- Bulk discounts were applied consistently and correctly across every
  fulfilled request, cross-checked against `calculate_quote_total`'s
  deterministic output.
- No customer-facing response leaked internal tool names, database errors, or
  cost/margin data — only price charged, discount rationale, and
  availability/rejection reasons, consistent with the "transparent and
  explainable, without over-exposing internals" requirement.
- The `finalize_sale` stock guardrail meant that even where the LLM's
  reasoning wavered, the ledger itself never recorded an oversold item.

## 3. Known Limitations (found during testing, addressed to varying degrees)

1. **Tool-call thrashing under `ToolCallingAgent`.** The first orchestrator
   implementation (a `ToolCallingAgent`) sometimes called its own
   `match_catalog_item` tool over a dozen times for the same three items
   without ever progressing to delegation, burning steps and tokens. Switching
   the orchestrator to `CodeAgent` resolved this for every case retested, but
   it's evidence that `gpt-4o-mini` tool-calling loops are not fully
   predictable — a stronger model or a planning_interval setting would likely
   reduce this further.
2. **Item-name mapping is the single biggest reliability risk.** Early testing
   showed the *same* customer phrase ("A4 glossy paper") being silently mapped
   to three different catalog entries by three different agents in one
   request, because each agent was asked to interpret the customer's wording
   itself. The fix was to make resolution a single deterministic tool
   (`match_catalog_item`) called once by the orchestrator, with the resolved
   name then passed verbatim to every worker — this is now the system's
   primary correctness guarantee instead of prompt instructions alone.
3. **Occasional "right decision, wrong stated reason."** In a couple of test
   runs, an item that was correctly excluded for insufficient stock / a missed
   delivery deadline was mis-described in the final customer-facing text as
   "not in our catalog" (or, rarely, omitted from the reply entirely). The
   underlying business decision and the ledger were still correct in every
   case; this is a natural-language *summarization* fidelity issue, not a
   transaction-correctness one. See improvement #1 below.

## 4. Suggestions for Further Improvement

1. **Replace free-form final-response composition with a templated
   assembler.** Right now the orchestrator writes the customer-facing reply as
   prose, which is where the "wrong stated reason" / "dropped item" issues in
   §3 originate. Each worker already returns a structured, well-defined
   per-item outcome; a deterministic Python function could assemble the final
   reply directly from those structured outcomes (one guaranteed line per
   original item, with the reason read straight from the matching tool
   result), and the LLM would only be used to phrase a short human-friendly
   wrapper around data it can no longer misstate.
2. **Give the quoting agent real competitive intelligence.** Its historical
   quotes are matched by `LIKE`-based keyword search in
   `search_quote_history`, which can surface irrelevant matches on common words
   (e.g. "paper") or miss relevant ones (e.g. "cups" wasn't tried for a cups
   order). A lightweight embedding-similarity search over past
   `quote_explanation`/`original_request` text would surface genuinely
   comparable past orders more reliably, letting the quoting agent justify
   discounts with real precedent instead of only the bulk-tier formula.
3. **(Stretch) Negotiation loop.** Per the project's "stand out" suggestions,
   a thin customer-simulating agent could re-submit a request with reduced
   quantities when an item is rejected for insufficient stock, letting the
   system propose a partial-fulfillment counter-offer automatically rather
   than just stating what couldn't be done.

## 5. Files in this submission

- `project_starter.py` — the single Python file containing all helper
  functions (unmodified) plus the full multi-agent implementation.
- `diagram/workflow_diagram.png` — the workflow diagram.
- `test_results.csv` — full output of the 20-request evaluation run.
- `REPORT.md` — this document.
- `quotes.csv`, `quote_requests.csv`, `quote_requests_sample.csv` — starter
  data files (unmodified), required for `project_starter.py` to run.
