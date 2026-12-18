import pandas as pd
import numpy as np
import os
import time
import dotenv
import ast
from sqlalchemy.sql import text
from datetime import datetime, timedelta
from typing import Dict, List, Union
from sqlalchemy import create_engine, Engine

# Create an SQLite database
db_engine = create_engine("sqlite:///munder_difflin.db")

# List containing the different kinds of papers
paper_supplies = [
    # Paper Types (priced per sheet unless specified)
    {"item_name": "A4 paper",                         "category": "paper",        "unit_price": 0.05},
    {"item_name": "Letter-sized paper",              "category": "paper",        "unit_price": 0.06},
    {"item_name": "Cardstock",                        "category": "paper",        "unit_price": 0.15},
    {"item_name": "Colored paper",                    "category": "paper",        "unit_price": 0.10},
    {"item_name": "Glossy paper",                     "category": "paper",        "unit_price": 0.20},
    {"item_name": "Matte paper",                      "category": "paper",        "unit_price": 0.18},
    {"item_name": "Recycled paper",                   "category": "paper",        "unit_price": 0.08},
    {"item_name": "Eco-friendly paper",               "category": "paper",        "unit_price": 0.12},
    {"item_name": "Poster paper",                     "category": "paper",        "unit_price": 0.25},
    {"item_name": "Banner paper",                     "category": "paper",        "unit_price": 0.30},
    {"item_name": "Kraft paper",                      "category": "paper",        "unit_price": 0.10},
    {"item_name": "Construction paper",               "category": "paper",        "unit_price": 0.07},
    {"item_name": "Wrapping paper",                   "category": "paper",        "unit_price": 0.15},
    {"item_name": "Glitter paper",                    "category": "paper",        "unit_price": 0.22},
    {"item_name": "Decorative paper",                 "category": "paper",        "unit_price": 0.18},
    {"item_name": "Letterhead paper",                 "category": "paper",        "unit_price": 0.12},
    {"item_name": "Legal-size paper",                 "category": "paper",        "unit_price": 0.08},
    {"item_name": "Crepe paper",                      "category": "paper",        "unit_price": 0.05},
    {"item_name": "Photo paper",                      "category": "paper",        "unit_price": 0.25},
    {"item_name": "Uncoated paper",                   "category": "paper",        "unit_price": 0.06},
    {"item_name": "Butcher paper",                    "category": "paper",        "unit_price": 0.10},
    {"item_name": "Heavyweight paper",                "category": "paper",        "unit_price": 0.20},
    {"item_name": "Standard copy paper",              "category": "paper",        "unit_price": 0.04},
    {"item_name": "Bright-colored paper",             "category": "paper",        "unit_price": 0.12},
    {"item_name": "Patterned paper",                  "category": "paper",        "unit_price": 0.15},

    # Product Types (priced per unit)
    {"item_name": "Paper plates",                     "category": "product",      "unit_price": 0.10},  # per plate
    {"item_name": "Paper cups",                       "category": "product",      "unit_price": 0.08},  # per cup
    {"item_name": "Paper napkins",                    "category": "product",      "unit_price": 0.02},  # per napkin
    {"item_name": "Disposable cups",                  "category": "product",      "unit_price": 0.10},  # per cup
    {"item_name": "Table covers",                     "category": "product",      "unit_price": 1.50},  # per cover
    {"item_name": "Envelopes",                        "category": "product",      "unit_price": 0.05},  # per envelope
    {"item_name": "Sticky notes",                     "category": "product",      "unit_price": 0.03},  # per sheet
    {"item_name": "Notepads",                         "category": "product",      "unit_price": 2.00},  # per pad
    {"item_name": "Invitation cards",                 "category": "product",      "unit_price": 0.50},  # per card
    {"item_name": "Flyers",                           "category": "product",      "unit_price": 0.15},  # per flyer
    {"item_name": "Party streamers",                  "category": "product",      "unit_price": 0.05},  # per roll
    {"item_name": "Decorative adhesive tape (washi tape)", "category": "product", "unit_price": 0.20},  # per roll
    {"item_name": "Paper party bags",                 "category": "product",      "unit_price": 0.25},  # per bag
    {"item_name": "Name tags with lanyards",          "category": "product",      "unit_price": 0.75},  # per tag
    {"item_name": "Presentation folders",             "category": "product",      "unit_price": 0.50},  # per folder

    # Large-format items (priced per unit)
    {"item_name": "Large poster paper (24x36 inches)", "category": "large_format", "unit_price": 1.00},
    {"item_name": "Rolls of banner paper (36-inch width)", "category": "large_format", "unit_price": 2.50},

    # Specialty papers
    {"item_name": "100 lb cover stock",               "category": "specialty",    "unit_price": 0.50},
    {"item_name": "80 lb text paper",                 "category": "specialty",    "unit_price": 0.40},
    {"item_name": "250 gsm cardstock",                "category": "specialty",    "unit_price": 0.30},
    {"item_name": "220 gsm poster paper",             "category": "specialty",    "unit_price": 0.35},
]

# Given below are some utility functions you can use to implement your multi-agent system

def generate_sample_inventory(paper_supplies: list, coverage: float = 0.4, seed: int = 137) -> pd.DataFrame:
    """
    Generate inventory for exactly a specified percentage of items from the full paper supply list.

    This function randomly selects exactly `coverage` × N items from the `paper_supplies` list,
    and assigns each selected item:
    - a random stock quantity between 200 and 800,
    - a minimum stock level between 50 and 150.

    The random seed ensures reproducibility of selection and stock levels.

    Args:
        paper_supplies (list): A list of dictionaries, each representing a paper item with
                               keys 'item_name', 'category', and 'unit_price'.
        coverage (float, optional): Fraction of items to include in the inventory (default is 0.4, or 40%).
        seed (int, optional): Random seed for reproducibility (default is 137).

    Returns:
        pd.DataFrame: A DataFrame with the selected items and assigned inventory values, including:
                      - item_name
                      - category
                      - unit_price
                      - current_stock
                      - min_stock_level
    """
    # Ensure reproducible random output
    np.random.seed(seed)

    # Calculate number of items to include based on coverage
    num_items = int(len(paper_supplies) * coverage)

    # Randomly select item indices without replacement
    selected_indices = np.random.choice(
        range(len(paper_supplies)),
        size=num_items,
        replace=False
    )

    # Extract selected items from paper_supplies list
    selected_items = [paper_supplies[i] for i in selected_indices]

    # Construct inventory records
    inventory = []
    for item in selected_items:
        inventory.append({
            "item_name": item["item_name"],
            "category": item["category"],
            "unit_price": item["unit_price"],
            "current_stock": np.random.randint(200, 800),  # Realistic stock range
            "min_stock_level": np.random.randint(50, 150)  # Reasonable threshold for reordering
        })

    # Return inventory as a pandas DataFrame
    return pd.DataFrame(inventory)

def init_database(db_engine: Engine, seed: int = 137) -> Engine:
    """
    Set up the Munder Difflin database with all required tables and initial records.

    This function performs the following tasks:
    - Creates the 'transactions' table for logging stock orders and sales
    - Loads customer inquiries from 'quote_requests.csv' into a 'quote_requests' table
    - Loads previous quotes from 'quotes.csv' into a 'quotes' table, extracting useful metadata
    - Generates a random subset of paper inventory using `generate_sample_inventory`
    - Inserts initial financial records including available cash and starting stock levels

    Args:
        db_engine (Engine): A SQLAlchemy engine connected to the SQLite database.
        seed (int, optional): A random seed used to control reproducibility of inventory stock levels.
                              Default is 137.

    Returns:
        Engine: The same SQLAlchemy engine, after initializing all necessary tables and records.

    Raises:
        Exception: If an error occurs during setup, the exception is printed and raised.
    """
    try:
        # ----------------------------
        # 1. Create an empty 'transactions' table schema
        # ----------------------------
        transactions_schema = pd.DataFrame({
            "id": [],
            "item_name": [],
            "transaction_type": [],  # 'stock_orders' or 'sales'
            "units": [],             # Quantity involved
            "price": [],             # Total price for the transaction
            "transaction_date": [],  # ISO-formatted date
        })
        transactions_schema.to_sql("transactions", db_engine, if_exists="replace", index=False)

        # Set a consistent starting date
        initial_date = datetime(2025, 1, 1).isoformat()

        # ----------------------------
        # 2. Load and initialize 'quote_requests' table
        # ----------------------------
        quote_requests_df = pd.read_csv("quote_requests.csv")
        quote_requests_df["id"] = range(1, len(quote_requests_df) + 1)
        quote_requests_df.to_sql("quote_requests", db_engine, if_exists="replace", index=False)

        # ----------------------------
        # 3. Load and transform 'quotes' table
        # ----------------------------
        quotes_df = pd.read_csv("quotes.csv")
        quotes_df["request_id"] = range(1, len(quotes_df) + 1)
        quotes_df["order_date"] = initial_date

        # Unpack metadata fields (job_type, order_size, event_type) if present
        if "request_metadata" in quotes_df.columns:
            quotes_df["request_metadata"] = quotes_df["request_metadata"].apply(
                lambda x: ast.literal_eval(x) if isinstance(x, str) else x
            )
            quotes_df["job_type"] = quotes_df["request_metadata"].apply(lambda x: x.get("job_type", ""))
            quotes_df["order_size"] = quotes_df["request_metadata"].apply(lambda x: x.get("order_size", ""))
            quotes_df["event_type"] = quotes_df["request_metadata"].apply(lambda x: x.get("event_type", ""))

        # Retain only relevant columns
        quotes_df = quotes_df[[
            "request_id",
            "total_amount",
            "quote_explanation",
            "order_date",
            "job_type",
            "order_size",
            "event_type"
        ]]
        quotes_df.to_sql("quotes", db_engine, if_exists="replace", index=False)

        # ----------------------------
        # 4. Generate inventory and seed stock
        # ----------------------------
        inventory_df = generate_sample_inventory(paper_supplies, seed=seed)

        # Seed initial transactions
        initial_transactions = []

        # Add a starting cash balance via a dummy sales transaction
        initial_transactions.append({
            "item_name": None,
            "transaction_type": "sales",
            "units": None,
            "price": 50000.0,
            "transaction_date": initial_date,
        })

        # Add one stock order transaction per inventory item
        for _, item in inventory_df.iterrows():
            initial_transactions.append({
                "item_name": item["item_name"],
                "transaction_type": "stock_orders",
                "units": item["current_stock"],
                "price": item["current_stock"] * item["unit_price"],
                "transaction_date": initial_date,
            })

        # Commit transactions to database
        pd.DataFrame(initial_transactions).to_sql("transactions", db_engine, if_exists="append", index=False)

        # Save the inventory reference table
        inventory_df.to_sql("inventory", db_engine, if_exists="replace", index=False)

        return db_engine

    except Exception as e:
        print(f"Error initializing database: {e}")
        raise

def create_transaction(
    item_name: str,
    transaction_type: str,
    quantity: int,
    price: float,
    date: Union[str, datetime],
) -> int:
    """
    This function records a transaction of type 'stock_orders' or 'sales' with a specified
    item name, quantity, total price, and transaction date into the 'transactions' table of the database.

    Args:
        item_name (str): The name of the item involved in the transaction.
        transaction_type (str): Either 'stock_orders' or 'sales'.
        quantity (int): Number of units involved in the transaction.
        price (float): Total price of the transaction.
        date (str or datetime): Date of the transaction in ISO 8601 format.

    Returns:
        int: The ID of the newly inserted transaction.

    Raises:
        ValueError: If `transaction_type` is not 'stock_orders' or 'sales'.
        Exception: For other database or execution errors.
    """
    try:
        # Convert datetime to ISO string if necessary
        date_str = date.isoformat() if isinstance(date, datetime) else date

        # Validate transaction type
        if transaction_type not in {"stock_orders", "sales"}:
            raise ValueError("Transaction type must be 'stock_orders' or 'sales'")

        # Prepare transaction record as a single-row DataFrame
        transaction = pd.DataFrame([{
            "item_name": item_name,
            "transaction_type": transaction_type,
            "units": quantity,
            "price": price,
            "transaction_date": date_str,
        }])

        # Insert the record into the database
        transaction.to_sql("transactions", db_engine, if_exists="append", index=False)

        # Fetch and return the ID of the inserted row
        result = pd.read_sql("SELECT last_insert_rowid() as id", db_engine)
        return int(result.iloc[0]["id"])

    except Exception as e:
        print(f"Error creating transaction: {e}")
        raise

def get_all_inventory(as_of_date: str) -> Dict[str, int]:
    """
    Retrieve a snapshot of available inventory as of a specific date.

    This function calculates the net quantity of each item by summing
    all stock orders and subtracting all sales up to and including the given date.

    Only items with positive stock are included in the result.

    Args:
        as_of_date (str): ISO-formatted date string (YYYY-MM-DD) representing the inventory cutoff.

    Returns:
        Dict[str, int]: A dictionary mapping item names to their current stock levels.
    """
    # SQL query to compute stock levels per item as of the given date
    query = """
        SELECT
            item_name,
            SUM(CASE
                WHEN transaction_type = 'stock_orders' THEN units
                WHEN transaction_type = 'sales' THEN -units
                ELSE 0
            END) as stock
        FROM transactions
        WHERE item_name IS NOT NULL
        AND transaction_date <= :as_of_date
        GROUP BY item_name
        HAVING stock > 0
    """

    # Execute the query with the date parameter
    result = pd.read_sql(query, db_engine, params={"as_of_date": as_of_date})

    # Convert the result into a dictionary {item_name: stock}
    return dict(zip(result["item_name"], result["stock"]))

def get_stock_level(item_name: str, as_of_date: Union[str, datetime]) -> pd.DataFrame:
    """
    Retrieve the stock level of a specific item as of a given date.

    This function calculates the net stock by summing all 'stock_orders' and
    subtracting all 'sales' transactions for the specified item up to the given date.

    Args:
        item_name (str): The name of the item to look up.
        as_of_date (str or datetime): The cutoff date (inclusive) for calculating stock.

    Returns:
        pd.DataFrame: A single-row DataFrame with columns 'item_name' and 'current_stock'.
    """
    # Convert date to ISO string format if it's a datetime object
    if isinstance(as_of_date, datetime):
        as_of_date = as_of_date.isoformat()

    # SQL query to compute net stock level for the item
    stock_query = """
        SELECT
            item_name,
            COALESCE(SUM(CASE
                WHEN transaction_type = 'stock_orders' THEN units
                WHEN transaction_type = 'sales' THEN -units
                ELSE 0
            END), 0) AS current_stock
        FROM transactions
        WHERE item_name = :item_name
        AND transaction_date <= :as_of_date
    """

    # Execute query and return result as a DataFrame
    return pd.read_sql(
        stock_query,
        db_engine,
        params={"item_name": item_name, "as_of_date": as_of_date},
    )

def get_supplier_delivery_date(input_date_str: str, quantity: int) -> str:
    """
    Estimate the supplier delivery date based on the requested order quantity and a starting date.

    Delivery lead time increases with order size:
        - ≤10 units: same day
        - 11–100 units: 1 day
        - 101–1000 units: 4 days
        - >1000 units: 7 days

    Args:
        input_date_str (str): The starting date in ISO format (YYYY-MM-DD).
        quantity (int): The number of units in the order.

    Returns:
        str: Estimated delivery date in ISO format (YYYY-MM-DD).
    """
    # Debug log (comment out in production if needed)
    print(f"FUNC (get_supplier_delivery_date): Calculating for qty {quantity} from date string '{input_date_str}'")

    # Attempt to parse the input date
    try:
        input_date_dt = datetime.fromisoformat(input_date_str.split("T")[0])
    except (ValueError, TypeError):
        # Fallback to current date on format error
        print(f"WARN (get_supplier_delivery_date): Invalid date format '{input_date_str}', using today as base.")
        input_date_dt = datetime.now()

    # Determine delivery delay based on quantity
    if quantity <= 10:
        days = 0
    elif quantity <= 100:
        days = 1
    elif quantity <= 1000:
        days = 4
    else:
        days = 7

    # Add delivery days to the starting date
    delivery_date_dt = input_date_dt + timedelta(days=days)

    # Return formatted delivery date
    return delivery_date_dt.strftime("%Y-%m-%d")

def get_cash_balance(as_of_date: Union[str, datetime]) -> float:
    """
    Calculate the current cash balance as of a specified date.

    The balance is computed by subtracting total stock purchase costs ('stock_orders')
    from total revenue ('sales') recorded in the transactions table up to the given date.

    Args:
        as_of_date (str or datetime): The cutoff date (inclusive) in ISO format or as a datetime object.

    Returns:
        float: Net cash balance as of the given date. Returns 0.0 if no transactions exist or an error occurs.
    """
    try:
        # Convert date to ISO format if it's a datetime object
        if isinstance(as_of_date, datetime):
            as_of_date = as_of_date.isoformat()

        # Query all transactions on or before the specified date
        transactions = pd.read_sql(
            "SELECT * FROM transactions WHERE transaction_date <= :as_of_date",
            db_engine,
            params={"as_of_date": as_of_date},
        )

        # Compute the difference between sales and stock purchases
        if not transactions.empty:
            total_sales = transactions.loc[transactions["transaction_type"] == "sales", "price"].sum()
            total_purchases = transactions.loc[transactions["transaction_type"] == "stock_orders", "price"].sum()
            return float(total_sales - total_purchases)

        return 0.0

    except Exception as e:
        print(f"Error getting cash balance: {e}")
        return 0.0


def generate_financial_report(as_of_date: Union[str, datetime]) -> Dict:
    """
    Generate a complete financial report for the company as of a specific date.

    This includes:
    - Cash balance
    - Inventory valuation
    - Combined asset total
    - Itemized inventory breakdown
    - Top 5 best-selling products

    Args:
        as_of_date (str or datetime): The date (inclusive) for which to generate the report.

    Returns:
        Dict: A dictionary containing the financial report fields:
            - 'as_of_date': The date of the report
            - 'cash_balance': Total cash available
            - 'inventory_value': Total value of inventory
            - 'total_assets': Combined cash and inventory value
            - 'inventory_summary': List of items with stock and valuation details
            - 'top_selling_products': List of top 5 products by revenue
    """
    # Normalize date input
    if isinstance(as_of_date, datetime):
        as_of_date = as_of_date.isoformat()

    # Get current cash balance
    cash = get_cash_balance(as_of_date)

    # Get current inventory snapshot
    inventory_df = pd.read_sql("SELECT * FROM inventory", db_engine)
    inventory_value = 0.0
    inventory_summary = []

    # Compute total inventory value and summary by item
    for _, item in inventory_df.iterrows():
        stock_info = get_stock_level(item["item_name"], as_of_date)
        stock = stock_info["current_stock"].iloc[0]
        item_value = stock * item["unit_price"]
        inventory_value += item_value

        inventory_summary.append({
            "item_name": item["item_name"],
            "stock": stock,
            "unit_price": item["unit_price"],
            "value": item_value,
        })

    # Identify top-selling products by revenue
    top_sales_query = """
        SELECT item_name, SUM(units) as total_units, SUM(price) as total_revenue
        FROM transactions
        WHERE transaction_type = 'sales' AND transaction_date <= :date
        GROUP BY item_name
        ORDER BY total_revenue DESC
        LIMIT 5
    """
    top_sales = pd.read_sql(top_sales_query, db_engine, params={"date": as_of_date})
    top_selling_products = top_sales.to_dict(orient="records")

    return {
        "as_of_date": as_of_date,
        "cash_balance": cash,
        "inventory_value": inventory_value,
        "total_assets": cash + inventory_value,
        "inventory_summary": inventory_summary,
        "top_selling_products": top_selling_products,
    }


def search_quote_history(search_terms: List[str], limit: int = 5) -> List[Dict]:
    """
    Retrieve a list of historical quotes that match any of the provided search terms.

    The function searches both the original customer request (from `quote_requests`) and
    the explanation for the quote (from `quotes`) for each keyword. Results are sorted by
    most recent order date and limited by the `limit` parameter.

    Args:
        search_terms (List[str]): List of terms to match against customer requests and explanations.
        limit (int, optional): Maximum number of quote records to return. Default is 5.

    Returns:
        List[Dict]: A list of matching quotes, each represented as a dictionary with fields:
            - original_request
            - total_amount
            - quote_explanation
            - job_type
            - order_size
            - event_type
            - order_date
    """
    conditions = []
    params = {}

    # Build SQL WHERE clause using LIKE filters for each search term
    for i, term in enumerate(search_terms):
        param_name = f"term_{i}"
        conditions.append(
            f"(LOWER(qr.response) LIKE :{param_name} OR "
            f"LOWER(q.quote_explanation) LIKE :{param_name})"
        )
        params[param_name] = f"%{term.lower()}%"

    # Combine conditions; fallback to always-true if no terms provided
    where_clause = " AND ".join(conditions) if conditions else "1=1"

    # Final SQL query to join quotes with quote_requests
    query = f"""
        SELECT
            qr.response AS original_request,
            q.total_amount,
            q.quote_explanation,
            q.job_type,
            q.order_size,
            q.event_type,
            q.order_date
        FROM quotes q
        JOIN quote_requests qr ON q.request_id = qr.id
        WHERE {where_clause}
        ORDER BY q.order_date DESC
        LIMIT {limit}
    """

    # Execute parameterized query
    with db_engine.connect() as conn:
        result = conn.execute(text(query), params)
        return [dict(row._mapping) for row in result]

########################
########################
########################
# YOUR MULTI AGENT STARTS HERE
########################
########################
########################


# ---------------------------------------------------------------------------
# Environment / model setup
# ---------------------------------------------------------------------------
# Loads UDACITY_OPENAI_API_KEY from .env and points the OpenAI client at the
# Vocareum proxy (https://openai.vocareum.com/v1) instead of api.openai.com.
dotenv.load_dotenv()

from smolagents import ToolCallingAgent, CodeAgent, OpenAIServerModel, tool

MODEL_ID = "gpt-4o-mini"

model = OpenAIServerModel(
    model_id=MODEL_ID,
    api_base="https://openai.vocareum.com/v1",
    api_key=os.environ["UDACITY_OPENAI_API_KEY"],
)

# Bulk-discount tiers applied to the combined unit count of a quote.
# (minimum total units, discount fraction) — first match wins, checked richest-first.
BULK_DISCOUNT_TIERS = [(1000, 0.15), (500, 0.10), (100, 0.05)]

_CATALOG_BY_NAME = {item["item_name"]: item for item in paper_supplies}

CATALOG_TEXT = "\n".join(
    f"- {item['item_name']} (category: {item['category']}, unit price: ${item['unit_price']:.2f})"
    for item in paper_supplies
)


import difflib

# Keyword -> catalog item name, ordered most-specific-first. A free-text item
# description is matched against these BEFORE falling back to fuzzy string
# matching, because a distinguishing finish/type/product word (e.g. "glossy",
# "cardstock") is a stronger signal than a generic paper size (e.g. "A4").
_KEYWORD_TO_CATALOG = [
    ("decorative adhesive tape", "Decorative adhesive tape (washi tape)"),
    ("washi tape", "Decorative adhesive tape (washi tape)"),
    ("washi", "Decorative adhesive tape (washi tape)"),
    ("name tags with lanyards", "Name tags with lanyards"),
    ("lanyard", "Name tags with lanyards"),
    ("name tag", "Name tags with lanyards"),
    ("presentation folder", "Presentation folders"),
    ("large poster paper", "Large poster paper (24x36 inches)"),
    ("poster board", "Poster paper"),
    ("24x36", "Large poster paper (24x36 inches)"),
    ("24 x 36", "Large poster paper (24x36 inches)"),
    ("rolls of banner paper", "Rolls of banner paper (36-inch width)"),
    ("36-inch", "Rolls of banner paper (36-inch width)"),
    ("36 inch", "Rolls of banner paper (36-inch width)"),
    ("100 lb cover stock", "100 lb cover stock"),
    ("100 lb", "100 lb cover stock"),
    ("80 lb text paper", "80 lb text paper"),
    ("80 lb", "80 lb text paper"),
    ("250 gsm", "250 gsm cardstock"),
    ("220 gsm", "220 gsm poster paper"),
    ("party streamer", "Party streamers"),
    ("streamer", "Party streamers"),
    ("paper party bag", "Paper party bags"),
    ("party bag", "Paper party bags"),
    ("invitation card", "Invitation cards"),
    ("invitation", "Invitation cards"),
    ("sticky note", "Sticky notes"),
    ("notepad", "Notepads"),
    ("note pad", "Notepads"),
    ("table cover", "Table covers"),
    ("envelope", "Envelopes"),
    ("disposable cup", "Disposable cups"),
    ("biodegradable cup", "Disposable cups"),
    ("paper cup", "Paper cups"),
    ("cup", "Paper cups"),
    ("paper plate", "Paper plates"),
    ("biodegradable plate", "Paper plates"),
    ("plate", "Paper plates"),
    ("paper napkin", "Paper napkins"),
    ("table napkin", "Paper napkins"),
    ("napkin", "Paper napkins"),
    ("flyer", "Flyers"),
    ("glossy", "Glossy paper"),
    ("matte", "Matte paper"),
    ("cardstock", "Cardstock"),
    ("card stock", "Cardstock"),
    ("construction paper", "Construction paper"),
    ("recycled", "Recycled paper"),
    ("eco-friendly", "Eco-friendly paper"),
    ("eco friendly", "Eco-friendly paper"),
    ("kraft", "Kraft paper"),
    ("wrapping", "Wrapping paper"),
    ("glitter", "Glitter paper"),
    ("decorative paper", "Decorative paper"),
    ("letterhead", "Letterhead paper"),
    ("crepe", "Crepe paper"),
    ("photo paper", "Photo paper"),
    ("uncoated", "Uncoated paper"),
    ("butcher", "Butcher paper"),
    ("heavyweight", "Heavyweight paper"),
    ("bright-colored", "Bright-colored paper"),
    ("bright colored", "Bright-colored paper"),
    ("patterned", "Patterned paper"),
    ("colored paper", "Colored paper"),
    ("colorful paper", "Colored paper"),
    ("colored", "Colored paper"),
    ("colorful", "Colored paper"),
    ("banner paper", "Banner paper"),
    ("banner", "Banner paper"),
    ("poster paper", "Poster paper"),
    ("poster", "Poster paper"),
    ("legal-size", "Legal-size paper"),
    ("legal size", "Legal-size paper"),
    ("letter-sized", "Letter-sized paper"),
    ("letter sized", "Letter-sized paper"),
    ("8.5\"x11\"", "Letter-sized paper"),
    ("8.5x11", "Letter-sized paper"),
    ("standard copy paper", "Standard copy paper"),
    ("copy paper", "Standard copy paper"),
    ("printer paper", "Standard copy paper"),
    ("printing paper", "Standard copy paper"),
    ("a4", "A4 paper"),
]

_NON_CATALOG_HINTS = [
    "balloon", "ticket", "a3", "cardboard", "ribbon", "confetti", "candle",
    "tablecloth", "table cloth", "banner stand", "backdrop",
]


@tool
def match_catalog_item(description: str) -> str:
    """
    Resolves a free-text customer item description to the single closest EXACT
    catalog item name, using keyword rules (a specific finish/type like
    "glossy" or "cardstock" always wins over a generic size like "A4") with a
    fuzzy-match fallback. ALWAYS call this for every requested item before
    delegating to other agents — never guess a catalog name yourself.

    Args:
        description: The customer's free-text description of one item (e.g. "heavy cardstock (white)").
    """
    text = description.lower()
    for hint in _NON_CATALOG_HINTS:
        if hint in text:
            return f"NOT_IN_CATALOG (no match for '{description}' — this product is not something we carry)"
    for keyword, catalog_name in _KEYWORD_TO_CATALOG:
        if keyword in text:
            return catalog_name
    close = difflib.get_close_matches(description, _CATALOG_BY_NAME.keys(), n=1, cutoff=0.5)
    if close:
        return close[0]
    return f"NOT_IN_CATALOG (no match for '{description}' — this product is not something we carry)"


# The simulation only ever operates within 2025 (seed data starts 2025-01-01,
# all sample requests fall in April-May 2025). Any date outside this range
# passed to a transaction/date tool is necessarily an LLM date-hallucination,
# not a real business date — reject it instead of silently corrupting the
# transaction timeline (and therefore delivery-ETA math).
_MIN_BUSINESS_DATE = "2025-01-01"
_MAX_BUSINESS_DATE = "2025-12-31"


def _validate_business_date(date_str: str) -> str:
    """Returns an error message if date_str is outside the valid operating range, else ''."""
    if not (_MIN_BUSINESS_DATE <= date_str <= _MAX_BUSINESS_DATE):
        return (
            f"ERROR: '{date_str}' is not a valid date for this request — it is "
            f"outside the company's 2025 operating window. You likely used the "
            f"wrong date; re-check the request date you were actually given in "
            f"your task and retry with that exact date."
        )
    return ""


def _bulk_discount_for_units(total_units: float):
    """Internal helper (not an agent tool): returns the discount fraction for a unit count."""
    for min_units, pct in BULK_DISCOUNT_TIERS:
        if total_units >= min_units:
            return pct
    return 0.0


"""Set up tools for your agents to use, these should be methods that combine the database functions above
 and apply criteria to them to ensure that the flow of the system is correct."""


# ---------------------------------------------------------------------------
# Tools for the Inventory Agent
# Responsibility: answer "what do we have" and "can we get more", and decide
# whether/how much to reorder from the supplier. Owns the financial health
# checks (cash balance, financial report) used to gate large reorders.
# ---------------------------------------------------------------------------

@tool
def check_inventory_snapshot(as_of_date: str) -> str:
    """
    Returns the full inventory snapshot (every in-stock item and its quantity) as of a date.
    Use this to get a company-wide view of what is currently on hand.

    Args:
        as_of_date: Cutoff date in ISO format (YYYY-MM-DD).
    """
    err = _validate_business_date(as_of_date)
    if err:
        return err
    inventory = get_all_inventory(as_of_date)
    if not inventory:
        return f"No items currently in stock as of {as_of_date}."
    lines = [f"{name}: {int(qty)} units" for name, qty in sorted(inventory.items())]
    return "Current inventory as of " + as_of_date + ":\n" + "\n".join(lines)


@tool
def check_item_stock(item_name: str, as_of_date: str) -> str:
    """
    Returns the current stock level for one specific catalog item as of a date.
    The item_name must exactly match a name in the company catalog.

    Args:
        item_name: Exact catalog item name to check.
        as_of_date: Cutoff date in ISO format (YYYY-MM-DD).
    """
    if item_name not in _CATALOG_BY_NAME:
        return (
            f"ERROR: '{item_name}' does not exactly match any catalog item name "
            f"(this is a naming mismatch, not necessarily a stock issue) — "
            f"re-check the catalog list and retry with the exact matching name, "
            f"or report it as not carried if truly nothing matches."
        )
    err = _validate_business_date(as_of_date)
    if err:
        return err
    df = get_stock_level(item_name, as_of_date)
    stock = int(df.iloc[0]["current_stock"]) if not df.empty else 0
    return f"{item_name}: {stock} units in stock as of {as_of_date}."


@tool
def estimate_restock_eta(order_date: str, quantity: int) -> str:
    """
    Estimates the date a supplier restock order would arrive, given the quantity
    being ordered. Use this with the SHORTFALL quantity (not the full requested
    quantity) when some stock is already on hand.

    Args:
        order_date: ISO date (YYYY-MM-DD) the restock order would be placed. This
            MUST be the request date you were given — never a different or
            invented date.
        quantity: Number of units being reordered from the supplier.
    """
    err = _validate_business_date(order_date)
    if err:
        return err
    eta = get_supplier_delivery_date(order_date, quantity)
    return f"A supplier restock of {quantity} units ordered on {order_date} would arrive by {eta}."


@tool
def place_reorder(item_name: str, quantity: int, order_date: str) -> str:
    """
    Places (logs) a stock order transaction with the supplier for a catalog item,
    at the item's standard catalog unit price. Only call this for items that
    exist in the catalog and when current stock is insufficient to cover demand.

    Args:
        item_name: Exact catalog item name being reordered.
        quantity: Number of units to order from the supplier.
        order_date: ISO date (YYYY-MM-DD) the order is placed. This MUST be the
            request date you were given — never a different or invented date.
    """
    if item_name not in _CATALOG_BY_NAME:
        return f"Cannot reorder '{item_name}': not a recognized catalog item."
    if quantity <= 0:
        return f"No reorder placed for {item_name}: quantity must be positive (stock already sufficient)."
    err = _validate_business_date(order_date)
    if err:
        return err
    unit_price = _CATALOG_BY_NAME[item_name]["unit_price"]
    total_cost = round(quantity * unit_price, 2)
    txn_id = create_transaction(item_name, "stock_orders", quantity, total_cost, order_date)
    return f"Reorder placed (transaction #{txn_id}): {quantity} units of {item_name} for ${total_cost:.2f}."


@tool
def get_cash_on_hand(as_of_date: str) -> str:
    """
    Returns the company's current cash balance as of a date. Use this before
    placing a large reorder to confirm the company can afford it.

    Args:
        as_of_date: Cutoff date in ISO format (YYYY-MM-DD).
    """
    err = _validate_business_date(as_of_date)
    if err:
        return err
    cash = get_cash_balance(as_of_date)
    return f"Cash balance as of {as_of_date}: ${cash:.2f}"


@tool
def get_financial_health(as_of_date: str) -> str:
    """
    Returns a financial health summary (cash balance, inventory value, total
    assets) as of a date. Use this as a pre-flight check before approving a
    large reorder or a large sale.

    Args:
        as_of_date: Cutoff date in ISO format (YYYY-MM-DD).
    """
    err = _validate_business_date(as_of_date)
    if err:
        return err
    report = generate_financial_report(as_of_date)
    return (
        f"As of {as_of_date} — cash: ${report['cash_balance']:.2f}, "
        f"inventory value: ${report['inventory_value']:.2f}, "
        f"total assets: ${report['total_assets']:.2f}."
    )


inventory_agent = ToolCallingAgent(
    tools=[
        check_inventory_snapshot,
        check_item_stock,
        estimate_restock_eta,
        place_reorder,
        get_cash_on_hand,
        get_financial_health,
    ],
    model=model,
    name="inventory_agent",
    description=(
        "Give this agent a list of requested catalog items with quantities and the "
        "request date. It checks current stock for each item, reorders any shortfall "
        "from the supplier (after confirming the company can afford it), and reports "
        "back — per item — the quantity available now, whether a reorder was placed, "
        "and the date the FULL requested quantity will be available."
    ),
    instructions=(
        "You manage inventory and supplier reordering for Beaver's Choice Paper Company.\n\n"
        f"Company catalog (use these EXACT item names):\n{CATALOG_TEXT}\n\n"
        "For each requested item:\n"
        "1. Call check_item_stock to find current stock as of the request date.\n"
        "2. If an item name is not in the catalog, say so plainly and do not try to order it.\n"
        "3. Compute shortfall = requested_quantity - current_stock.\n"
        "4. STRICT RULE: if shortfall <= 0, current stock already covers the full "
        "requested quantity. Do NOT call place_reorder or estimate_restock_eta for this "
        "item under any circumstances — it is available immediately (as of the request "
        "date). Reordering stock that is not needed wastes company cash and is a "
        "mistake.\n"
        "5. Only if shortfall > 0: call get_cash_on_hand and get_financial_health to "
        "confirm the company has enough cash to cover the shortfall's cost; if not, say "
        "the reorder could not be placed and why. If affordable, call place_reorder "
        "with quantity=shortfall (NOT the full requested quantity), then call "
        "estimate_restock_eta with that SAME shortfall quantity to find when the top-up "
        "arrives. The date the full requested quantity is available is that ETA.\n\n"
        "Use only the EXACT item names you were given in the task; never substitute, "
        "abbreviate, or re-map them to a different catalog entry yourself — the names "
        "you receive are already the correct catalog names. For EVERY date argument "
        "(order_date, as_of_date), use EXACTLY the request date you were given in "
        "your task text — never a different, earlier, or invented date; this is a "
        "2025 business and using any other date will corrupt the record. Report back "
        "concisely, one line per item, including: item name, units available now, "
        "units reordered (if any), and the date the full requested quantity will be "
        "available. Never invent stock numbers — only use what the tools return. "
        "Call final_answer as the ONLY tool call in your final step."
    ),
    max_steps=12,
)


# ---------------------------------------------------------------------------
# Tools for the Quoting Agent
# Responsibility: turn a priced catalog lookup + bulk-discount rule + relevant
# quote history into a competitive, explainable price quote. Does not touch
# inventory or book any transactions.
# ---------------------------------------------------------------------------

@tool
def find_similar_past_quotes(search_terms: List[str], limit: int = 5) -> str:
    """
    Searches historical quotes for ones matching any of the given search terms
    (e.g. item names, job type, event type) to help gauge competitive, consistent
    pricing and discounting for similar orders.

    Args:
        search_terms: Keywords to match against past customer requests and quote explanations.
        limit: Maximum number of historical quotes to return.
    """
    rows = search_quote_history(search_terms, limit=limit)
    if not rows:
        return "No comparable historical quotes found."
    lines = []
    for r in rows:
        lines.append(
            f"- ${r['total_amount']:.2f} for a {r['order_size']} {r['job_type']} "
            f"{r['event_type']} order: {r['quote_explanation']}"
        )
    return "\n".join(lines)


@tool
def calculate_quote_total(item_names: List[str], quantities: List[int]) -> str:
    """
    Computes the catalog subtotal for the given items/quantities and applies the
    company's bulk-discount tiers based on the combined unit count across all
    items in the order: 5% off at 100+ total units, 10% off at 500+, 15% off at
    1000+. Use this for the authoritative price — do not compute totals by hand.

    Args:
        item_names: Exact catalog item names (same order as quantities).
        quantities: Requested quantity for each corresponding item.
    """
    subtotal = 0.0
    missing = []
    priced_lines = []
    for name, qty in zip(item_names, quantities):
        item = _CATALOG_BY_NAME.get(name)
        if item is None:
            missing.append(name)
            continue
        line_total = item["unit_price"] * qty
        subtotal += line_total
        priced_lines.append(f"{name} x{qty} @ ${item['unit_price']:.2f} = ${line_total:.2f}")

    total_units = sum(q for n, q in zip(item_names, quantities) if n in _CATALOG_BY_NAME)
    discount_pct = _bulk_discount_for_units(total_units)
    final_total = round(subtotal * (1 - discount_pct), 2)

    result = "\n".join(priced_lines)
    result += (
        f"\nSubtotal: ${subtotal:.2f} for {total_units} total units. "
        f"Bulk discount tier: {discount_pct * 100:.0f}% off. "
        f"FINAL PRICE: ${final_total:.2f}."
    )
    if missing:
        result += f"\nNOTE - these items are not in our catalog and could not be priced: {', '.join(missing)}."
    return result


quoting_agent = ToolCallingAgent(
    tools=[find_similar_past_quotes, calculate_quote_total],
    model=model,
    name="quoting_agent",
    description=(
        "Give this agent a list of catalog items with quantities (and optionally the "
        "job/event context) and it returns a priced quote: a line-item breakdown, the "
        "bulk discount tier applied, the final total price, and a short, friendly "
        "customer-facing explanation referencing comparable past orders where relevant."
    ),
    instructions=(
        "You price customer orders for Beaver's Choice Paper Company.\n\n"
        f"Company catalog (use these EXACT item names when pricing):\n{CATALOG_TEXT}\n\n"
        "Always call calculate_quote_total to get the authoritative subtotal, discount "
        "tier, and final price — never compute totals yourself. Call "
        "find_similar_past_quotes with the item/job/event keywords to see how similar "
        "orders were priced and explained in the past, and use that to keep your tone "
        "and discount framing consistent. Use only the EXACT item names you were "
        "given; never substitute or re-map them yourself. Produce a short "
        "customer-facing explanation of the price and why the discount (if any) "
        "applies. Do not mention our unit cost basis or profit margin — only the "
        "price being charged and the discount. Call final_answer as the ONLY tool "
        "call in your final step."
    ),
    max_steps=8,
)


# ---------------------------------------------------------------------------
# Tools for the Sales Agent
# Responsibility: the final go/no-go gate for each item — re-verify stock right
# before booking (in case anything changed), confirm the delivery date we can
# promise still meets the customer's deadline, and record the transaction.
# ---------------------------------------------------------------------------

@tool
def verify_stock_before_booking(item_name: str, quantity: int, as_of_date: str) -> str:
    """
    Final stock check for one item immediately before booking a sale, to avoid
    overselling if inventory changed since the inventory agent's earlier check.

    Args:
        item_name: Exact catalog item name.
        quantity: Units the customer wants to buy.
        as_of_date: Cutoff date in ISO format (YYYY-MM-DD).
    """
    if item_name not in _CATALOG_BY_NAME:
        return (
            f"ERROR: '{item_name}' does not exactly match any catalog item name "
            f"(this is a naming mismatch, not a stock issue) — use the exact "
            f"catalog name you were given by the orchestrator."
        )
    err = _validate_business_date(as_of_date)
    if err:
        return err
    df = get_stock_level(item_name, as_of_date)
    stock = int(df.iloc[0]["current_stock"]) if not df.empty else 0
    ok = stock >= quantity
    return f"{item_name}: {stock} in stock, {quantity} needed -> {'OK, can book' if ok else 'INSUFFICIENT, cannot book full quantity'}."


@tool
def confirm_delivery_feasible(available_by_date: str, needed_by_date: str) -> str:
    """
    Compares the date we can have an item available (already accounting for any
    supplier restock lead time) against the customer's requested delivery
    deadline, and states plainly whether that is feasible.

    Args:
        available_by_date: ISO date (YYYY-MM-DD) the item will be available (from the inventory agent's report).
        needed_by_date: ISO date (YYYY-MM-DD) the customer needs it by. Pass an empty string if no deadline was given.
    """
    err = _validate_business_date(available_by_date)
    if err:
        return err
    if not needed_by_date:
        return f"Customer gave no specific deadline. Item will be available by {available_by_date}."
    feasible = available_by_date <= needed_by_date
    verdict = "FEASIBLE" if feasible else "NOT FEASIBLE"
    return (
        f"Available by {available_by_date}; customer needs it by {needed_by_date} -> {verdict}."
    )


@tool
def allocate_line_item_price(item_names: List[str], quantities: List[int], discount_pct: float) -> str:
    """
    Computes the final discounted price for each line item individually, using
    catalog unit prices and the single overall discount fraction already
    approved for the order (from the quoting agent). Use this to get the exact
    per-item amount to pass to finalize_sale.

    Args:
        item_names: Exact catalog item names (same order as quantities).
        quantities: Quantity for each corresponding item.
        discount_pct: Overall discount fraction already approved for this order (e.g. 0.10 for 10%).
    """
    lines = []
    for name, qty in zip(item_names, quantities):
        item = _CATALOG_BY_NAME.get(name)
        if item is None:
            lines.append(f"{name}: NOT IN CATALOG, cannot price.")
            continue
        price = round(item["unit_price"] * qty * (1 - discount_pct), 2)
        lines.append(f"{name}: qty {qty} -> line price ${price:.2f}")
    return "\n".join(lines)


@tool
def finalize_sale(item_name: str, quantity: int, total_price: float, sale_date: str) -> str:
    """
    Books a completed sale: records the transaction and recognizes revenue.
    Only call this after verify_stock_before_booking confirms sufficient stock
    AND confirm_delivery_feasible confirms the deadline can be met.

    Args:
        item_name: Exact catalog item name sold.
        quantity: Units sold.
        total_price: Final (post-discount) price charged for this line item.
        sale_date: ISO date (YYYY-MM-DD) the sale is booked.
    """
    # Hard guardrail: never oversell, regardless of what the calling agent
    # believes it already checked. This is the last line of defense against
    # an LLM mistakenly booking an item that failed its stock check.
    if item_name not in _CATALOG_BY_NAME:
        return f"REFUSED: '{item_name}' is not a recognized catalog item. No sale booked."
    if quantity <= 0:
        return "REFUSED: quantity must be positive. No sale booked."
    err = _validate_business_date(sale_date)
    if err:
        return err
    stock_df = get_stock_level(item_name, sale_date)
    current_stock = int(stock_df.iloc[0]["current_stock"]) if not stock_df.empty else 0
    if current_stock < quantity:
        return (
            f"REFUSED: cannot book {quantity} units of {item_name} — only "
            f"{current_stock} in stock as of {sale_date}. No sale booked."
        )
    txn_id = create_transaction(item_name, "sales", quantity, total_price, sale_date)
    return f"Sale booked (transaction #{txn_id}): {quantity} units of {item_name} for ${total_price:.2f}."


sales_agent = ToolCallingAgent(
    tools=[
        verify_stock_before_booking,
        confirm_delivery_feasible,
        allocate_line_item_price,
        finalize_sale,
    ],
    model=model,
    name="sales_agent",
    description=(
        "Give this agent the approved items/quantities, the overall discount fraction "
        "and final price from the quote, the sale date, the date items will be "
        "available (from the inventory agent), and the customer's deadline (if any). "
        "It re-verifies stock, confirms the delivery deadline can be met, books the "
        "sale transaction(s) for whichever items pass both checks, and reports back "
        "what was actually sold versus what could not be booked and why."
    ),
    instructions=(
        "You are the final checkpoint before a sale is booked for Beaver's Choice "
        "Paper Company. You MUST process EVERY approved item independently and all "
        "the way through to a conclusion (booked OR rejected) — one item failing its "
        "checks must NEVER stop you from finishing the others. For EACH item:\n"
        "1. Call verify_stock_before_booking for that item.\n"
        "2. Call confirm_delivery_feasible for that item, using the availability date "
        "you were given and the customer's deadline.\n"
        "3. If BOTH checks pass for that item, call allocate_line_item_price (you may "
        "call this once for all items together) to get its exact final price, then "
        "call finalize_sale for that item to book it.\n"
        "4. If either check fails for that item, do NOT book it — move on and still "
        "process every remaining item the same way.\n"
        "finalize_sale itself will REFUSE and not book anything if its own internal "
        "stock check fails, regardless of what you believe — always trust its "
        "returned message: only report an item as booked if the message says "
        "'Sale booked', never if it says 'REFUSED'. Use only the EXACT item names "
        "you were given; never substitute or re-map them yourself. For the "
        "sale_date argument, use EXACTLY the sale date you were given — never a "
        "different, earlier, or invented date. Call final_answer "
        "as the ONLY tool call in your final step, only once every single item has "
        "reached a conclusion (booked or rejected with a reason). Report back, per "
        "item, whether it was booked (with the price charged) or rejected (with the "
        "specific reason: insufficient stock, or the delivery deadline cannot be met)."
    ),
    max_steps=12,
)


# ---------------------------------------------------------------------------
# Orchestrator agent
# Responsibility: understand the customer's free-text request, delegate to the
# three worker agents in order, apply the accept/reject decision, and produce
# one clear, transparent, customer-facing response. Holds no business-data
# tools of its own beyond simple date comparison.
# ---------------------------------------------------------------------------

@tool
def is_date_on_or_before(date_a: str, date_b: str) -> str:
    """
    Deterministically compares two ISO dates (YYYY-MM-DD) and reports whether
    date_a falls on or before date_b. Use this instead of reasoning about
    calendar dates yourself.

    Args:
        date_a: First ISO date (YYYY-MM-DD).
        date_b: Second ISO date (YYYY-MM-DD).
    """
    return "true" if date_a <= date_b else "false"


orchestrator_agent = CodeAgent(
    tools=[is_date_on_or_before, match_catalog_item],
    model=model,
    managed_agents=[inventory_agent, quoting_agent, sales_agent],
    name="orchestrator_agent",
    description="Top-level orchestrator for Beaver's Choice Paper Company customer requests.",
    instructions=(
        "You are the customer-facing orchestrator for Beaver's Choice Paper Company, "
        "a paper and paper-products supplier. You receive a free-text customer request "
        "(which includes the request date) and must produce ONE final plain-text reply "
        "to the customer, via final_answer(...).\n\n"
        "You solve this by WRITING PYTHON CODE (not by calling one tool per step). "
        "Resolve all items in a single code block using a list comprehension or "
        "loop, e.g.:\n"
        "    items = [(\"A4 glossy paper\", 200), (\"heavy cardstock\", 100)]\n"
        "    resolved = [(match_catalog_item(desc), qty) for desc, qty in items]\n"
        "    print(resolved)\n"
        "Call match_catalog_item EXACTLY ONCE per distinct item phrase — never in "
        "a loop that repeats, never again in a later step for an item you've "
        "already resolved.\n\n"
        "Workflow for every request:\n"
        "1. Read the request and identify each distinct item phrase and its quantity, "
        "the request date, and any customer delivery deadline (convert to ISO "
        "YYYY-MM-DD; none if not stated).\n"
        "2. In ONE code block, call match_catalog_item(description) for every item "
        "phrase (never guess a catalog name yourself). If a result starts with "
        "'NOT_IN_CATALOG', exclude that item from the canonical list and remember "
        "to note separately that we don't carry it.\n"
        "3. CRITICAL: build ONE canonical item list using ONLY the exact strings "
        "match_catalog_item returned, each paired with its quantity. Reuse those "
        "EXACT same strings, unchanged, in every delegation below — to "
        "inventory_agent, quoting_agent, and sales_agent (each is callable as a "
        "Python function, e.g. inventory_agent(task=\"...\")). Never let an item be "
        "referred to by a different name in different delegations, and never pass "
        "the customer's original wording instead of the canonical catalog name.\n"
        "4. Call inventory_agent(task=...) with the canonical items/quantities and "
        "the request date. It returns, per item, units available and the date the "
        "full quantity will be available (after any reorder).\n"
        "5. Call quoting_agent(task=...) with the canonical items/quantities (and "
        "job/event context) to get the line-item prices, bulk discount tier, and "
        "final total.\n"
        "6. For each canonical item, decide feasibility: if the customer gave a "
        "deadline, use is_date_on_or_before(...) to check the inventory agent's "
        "availability date against it. If there is no deadline, treat it as feasible.\n"
        "7. Call sales_agent(task=...) ONLY with the items that are feasible, passing: "
        "the SAME canonical item names/quantities, the overall discount fraction and "
        "final price from the quote, the sale date (request date), each item's "
        "availability date, and the customer's deadline. It will re-verify and book "
        "the sale. Trust and faithfully relay what sales_agent reports back for each "
        "item (booked or refused) — do not claim an item was booked if sales_agent "
        "said it was refused or insufficient.\n"
        "8. Before writing the final reply, COUNT the distinct item phrases from "
        "the original request (including any that were NOT_IN_CATALOG or were "
        "excluded earlier for insufficient stock/deadline) — your reply's item "
        "list MUST have exactly that many lines, one per original item. Compose "
        "ONE final customer-facing response that includes, for EVERY "
        "item the customer originally asked for (using the customer's own product "
        "wording, not internal catalog names) — do not silently drop any requested "
        "item from the reply: whether it was fulfilled (with price) or not (with a "
        "clear, specific reason — out of catalog, insufficient stock within the "
        "deadline, etc). Include the discount applied and why, and the total amount "
        "actually charged for whatever was actually booked. Never mention internal "
        "tool or agent names, database errors, unit cost margins, or anything "
        "beyond what's relevant to the customer's own order. Before composing the "
        "reply, double-check each non-fulfilled item's stated reason against what "
        "the tools actually returned: only say 'not something we carry' if "
        "match_catalog_item returned NOT_IN_CATALOG for it; if it resolved to a "
        "real catalog item but was rejected for insufficient stock or a missed "
        "delivery deadline, say THAT instead — never say 'not in catalog' for an "
        "item that was actually resolved to a real catalog entry. Pass this single "
        "reply string to final_answer(...)."
    ),
    max_steps=15,
)


def call_multi_agent_system(request_with_date: str) -> str:
    """
    Entry point used by run_test_scenarios(): runs one customer request through
    the full orchestrator -> {inventory, quoting, sales} agent pipeline and
    returns the final customer-facing text response.
    """
    result = orchestrator_agent.run(request_with_date)
    return str(result)


# Run your test scenarios by writing them here. Make sure to keep track of them.

def run_test_scenarios():

    print("Initializing Database...")
    init_database(db_engine)
    try:
        quote_requests_sample = pd.read_csv("quote_requests_sample.csv")
        quote_requests_sample["request_date"] = pd.to_datetime(
            quote_requests_sample["request_date"], format="%m/%d/%y", errors="coerce"
        )
        quote_requests_sample.dropna(subset=["request_date"], inplace=True)
        quote_requests_sample = quote_requests_sample.sort_values("request_date")
    except Exception as e:
        print(f"FATAL: Error loading test data: {e}")
        return

    # Get initial state
    initial_date = quote_requests_sample["request_date"].min().strftime("%Y-%m-%d")
    report = generate_financial_report(initial_date)
    current_cash = report["cash_balance"]
    current_inventory = report["inventory_value"]

    ############
    ############
    ############
    # INITIALIZE YOUR MULTI AGENT SYSTEM HERE
    ############
    ############
    ############
    # (orchestrator_agent, inventory_agent, quoting_agent, and sales_agent are
    # already constructed at module load time above.)

    results = []
    for idx, row in quote_requests_sample.iterrows():
        request_date = row["request_date"].strftime("%Y-%m-%d")

        print(f"\n=== Request {idx+1} ===")
        print(f"Context: {row['job']} organizing {row['event']}")
        print(f"Request Date: {request_date}")
        print(f"Cash Balance: ${current_cash:.2f}")
        print(f"Inventory Value: ${current_inventory:.2f}")

        # Process request
        request_with_date = f"{row['request']} (Date of request: {request_date})"

        ############
        ############
        ############
        # USE YOUR MULTI AGENT SYSTEM TO HANDLE THE REQUEST
        ############
        ############
        ############

        try:
            response = call_multi_agent_system(request_with_date)
        except Exception as e:
            response = f"[SYSTEM ERROR - request not processed: {e}]"
            print(f"ERROR processing request {idx+1}: {e}")

        # Update state
        report = generate_financial_report(request_date)
        current_cash = report["cash_balance"]
        current_inventory = report["inventory_value"]

        print(f"Response: {response}")
        print(f"Updated Cash: ${current_cash:.2f}")
        print(f"Updated Inventory: ${current_inventory:.2f}")

        results.append(
            {
                "request_id": idx + 1,
                "request_date": request_date,
                "cash_balance": current_cash,
                "inventory_value": current_inventory,
                "response": response,
            }
        )

        time.sleep(1)

    # Final report
    final_date = quote_requests_sample["request_date"].max().strftime("%Y-%m-%d")
    final_report = generate_financial_report(final_date)
    print("\n===== FINAL FINANCIAL REPORT =====")
    print(f"Final Cash: ${final_report['cash_balance']:.2f}")
    print(f"Final Inventory: ${final_report['inventory_value']:.2f}")

    # Save results
    pd.DataFrame(results).to_csv("test_results.csv", index=False)
    return results


if __name__ == "__main__":
    results = run_test_scenarios()
