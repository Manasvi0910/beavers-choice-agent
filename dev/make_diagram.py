"""
Generates the workflow diagram for the Munder Difflin / Beaver's Choice
multi-agent system as a PNG image (diagram/workflow_diagram.png).

Run once: python make_diagram.py
"""

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.lines import Line2D

fig, ax = plt.subplots(figsize=(16, 12))
ax.set_xlim(0, 160)
ax.set_ylim(0, 120)
ax.axis("off")

AGENT_COLOR = "#2b3a67"
TOOL_COLOR = "#e8edf7"
DB_COLOR = "#5c3d2e"
IO_COLOR = "#4c7c59"
TEXT_DARK = "#1a1a1a"


def box(x, y, w, h, text, facecolor, edgecolor="black", fontsize=10, fontweight="bold",
        fontcolor="black", radius=1.2, lw=1.6, align="center"):
    b = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.2,rounding_size={radius}",
        linewidth=lw, edgecolor=edgecolor, facecolor=facecolor, zorder=2,
    )
    ax.add_patch(b)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
             fontsize=fontsize, fontweight=fontweight, color=fontcolor, zorder=3,
             wrap=True)
    return (x, y, w, h)


def arrow(p0, p1, label=None, color="black", style="-|>", lw=1.6, connectionstyle="arc3,rad=0.0",
           label_offset=(0, 1.2), fontsize=8):
    a = FancyArrowPatch(p0, p1, arrowstyle=style, mutation_scale=14,
                         linewidth=lw, color=color, connectionstyle=connectionstyle, zorder=1)
    ax.add_patch(a)
    if label:
        mx, my = (p0[0] + p1[0]) / 2 + label_offset[0], (p0[1] + p1[1]) / 2 + label_offset[1]
        ax.text(mx, my, label, ha="center", va="center", fontsize=fontsize, color=color,
                 bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="none", alpha=0.85))


# ---------------------------------------------------------------------------
# Title
# ---------------------------------------------------------------------------
ax.text(80, 117, "Beaver's Choice Paper Company — Multi-Agent System Workflow",
        ha="center", va="center", fontsize=18, fontweight="bold")
ax.text(80, 113.5, "smolagents  |  Orchestrator + 3 worker agents  |  all customer I/O is plain text",
        ha="center", va="center", fontsize=10.5, color="#444444")

# ---------------------------------------------------------------------------
# Customer inquiry (input)
# ---------------------------------------------------------------------------
cust_in = box(60, 103, 40, 6, "Customer Inquiry (free text)\ne.g. \"I need 200 sheets of A4 glossy\n paper and 100 sheets of cardstock...\"",
              IO_COLOR, fontcolor="white", fontsize=9)

# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------
orch = box(50, 89, 60, 10,
           "ORCHESTRATOR AGENT\nParses request → delegates to workers in sequence →\n"
           "applies accept/reject decision rule → composes final\ncustomer-facing response (with rationale)",
           AGENT_COLOR, fontcolor="white", fontsize=10)

arrow((80, 103), (80, 99), color=IO_COLOR, lw=2)

# ---------------------------------------------------------------------------
# Worker agents
# ---------------------------------------------------------------------------
inv_agent = box(4, 66, 46, 9, "INVENTORY AGENT\nStock checks, reorder decisions,\nfinancial health checks",
                AGENT_COLOR, fontcolor="white", fontsize=10)
quote_agent = box(57, 66, 46, 9, "QUOTING AGENT\nHistory-aware pricing with\nbulk discount strategy",
                   AGENT_COLOR, fontcolor="white", fontsize=10)
sales_agent = box(110, 66, 46, 9, "SALES AGENT\nFeasibility-gated order\nfinalization",
                   AGENT_COLOR, fontcolor="white", fontsize=10)

# orchestrator <-> workers
arrow((65, 89), (27, 75), label="1. item list +\nrequest date", connectionstyle="arc3,rad=-0.15")
arrow((27, 75), (65, 89), label="stock status,\ndelivery ETA, reorder\naction taken", connectionstyle="arc3,rad=-0.3", color="#555555", label_offset=(-8, -2))

arrow((80, 89), (80, 75), label="2. item list + qty\n+ stock/delivery facts", connectionstyle="arc3,rad=0.0")
arrow((84, 75), (84, 89), label="priced quote +\nexplanation", connectionstyle="arc3,rad=0.25", color="#555555", label_offset=(10,-2))

arrow((95, 89), (133, 75), label="3. approved items +\nfinal price (if feasible)", connectionstyle="arc3,rad=0.15")
arrow((133, 75), (95, 89), label="sale confirmation /\nupdated cash balance", connectionstyle="arc3,rad=0.3", color="#555555", label_offset=(8,-2))

# ---------------------------------------------------------------------------
# Tool boxes under each agent (with helper-function mapping)
# ---------------------------------------------------------------------------

def tool(x, y, w, h, name, purpose, func):
    box(x, y, w, h, f"{name}\n{purpose}\n→ wraps: {func}", TOOL_COLOR,
        edgecolor="#2b3a67", fontcolor="#1a1a1a", fontsize=7.6, fontweight="normal", lw=1.0, radius=0.6)

# Inventory agent tools
tool(2, 53, 25, 11, "check_inventory_snapshot", "full stock-on-hand snapshot as of a date", "get_all_inventory")
tool(28, 53, 24, 11, "check_item_stock", "stock level for one requested item", "get_stock_level")
tool(2, 40, 25, 11, "estimate_restock_eta", "supplier lead time if item is short", "get_supplier_delivery_date")
tool(28, 40, 24, 11, "place_reorder", "logs a restock purchase when below min_stock_level", "create_transaction")
tool(2, 27, 25, 11, "get_cash_on_hand", "pre-reorder affordability check", "get_cash_balance")
tool(28, 27, 24, 11, "get_financial_health", "cash + inventory health check before large orders", "generate_financial_report")

# Quoting agent tools
tool(57, 53, 46, 11, "find_similar_past_quotes", "retrieves comparable historical quotes/pricing patterns\nfor the requested items/job/event type", "search_quote_history")
tool(57, 40, 46, 11, "price_catalog_lookup", "internal: per-unit prices from the paper_supplies catalog,\nused with bulk-discount rules (5% / 10% / 15% tiers)", "paper_supplies (static data)")

# Sales agent tools
tool(110, 53, 46, 11, "confirm_delivery_feasible", "checks requested-by date against supplier lead time", "get_supplier_delivery_date")
tool(110, 40, 46, 11, "finalize_sale", "records the sale transaction and recognizes revenue", "create_transaction")
tool(110, 27, 46, 11, "verify_stock_before_booking", "re-checks on-hand stock immediately before booking", "get_stock_level")

# connectors agent -> its tools
for ax_, ay_ in [(27, 66), (80, 66), (133, 66)]:
    arrow((ax_, ay_), (ax_, 64), color="#2b3a67", lw=1.2, style="-")

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
db = box(30, 6, 100, 10,
         "SQLite DATABASE  (munder_difflin.db)\ntables: transactions · inventory · quotes · quote_requests",
         DB_COLOR, fontcolor="white", fontsize=11)

for x_ in [14, 40, 80, 133]:
    arrow((x_, 27), (x_ if 30 <= x_ <= 130 else max(30, min(130, x_)), 16),
          color="#5c3d2e", lw=1.4, connectionstyle="arc3,rad=0.0")

ax.text(80, 18.2, "all tool calls read/write this single database — shared source of truth for every agent",
        ha="center", va="center", fontsize=8.5, color="#5c3d2e", style="italic")

# ---------------------------------------------------------------------------
# Final response (output)
# ---------------------------------------------------------------------------
resp = box(60, 0, 40, 0, "", "none", edgecolor="none")  # placeholder spacer (unused)

final_out = box(60, 95, 0, 0, "", "none", edgecolor="none")  # placeholder (unused)

ax.annotate("", xy=(140, 94), xytext=(110, 94),
            arrowprops=dict(arrowstyle="-|>", color=IO_COLOR, lw=2))
final_resp = box(118, 89, 40, 10,
                  "FINAL RESPONSE TO CUSTOMER\nQuote / confirmation / rejection reason\n(no internal $ margins or system errors exposed)",
                  IO_COLOR, fontcolor="white", fontsize=9)

# ---------------------------------------------------------------------------
# Legend
# ---------------------------------------------------------------------------
legend_elements = [
    Line2D([0], [0], marker='s', color='w', markerfacecolor=AGENT_COLOR, markersize=14, label='Agent'),
    Line2D([0], [0], marker='s', color='w', markerfacecolor=TOOL_COLOR, markeredgecolor='#2b3a67', markersize=14, label='Tool (wraps starter helper function)'),
    Line2D([0], [0], marker='s', color='w', markerfacecolor=DB_COLOR, markersize=14, label='Shared database'),
    Line2D([0], [0], marker='s', color='w', markerfacecolor=IO_COLOR, markersize=14, label='Customer-facing text I/O'),
]
ax.legend(handles=legend_elements, loc="lower left", bbox_to_anchor=(0.0, -0.06), ncol=4, frameon=False, fontsize=9)

plt.tight_layout()
plt.savefig("diagram/workflow_diagram.png", dpi=200, bbox_inches="tight")
print("Saved diagram/workflow_diagram.png")
