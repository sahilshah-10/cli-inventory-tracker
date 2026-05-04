"""
cli-inventory-tracker/inventory.py
------------------------------------
A menu-driven CLI app to track hardware and software assets.
Stores everything in a local SQLite database. Exports to CSV.
No internet required. No cloud. Just you, Python, and a database file.

built this because spreadsheets are cooked and we deserved better fr.

Usage
-----
    python inventory.py              # interactive menu (recommended)
    python inventory.py add          # jump straight to add
    python inventory.py list         # list all assets
    python inventory.py search       # search assets
    python inventory.py export       # export to CSV
    python inventory.py --help       # full argument reference
"""

import argparse
import csv
import os
import sqlite3
import sys
from datetime import datetime

from colorama import Fore, Style, init
from tabulate import tabulate

init(autoreset=True)

# ── Constants ─────────────────────────────────────────────────────────────────

DB_FILE      = "inventory.db"
EXPORT_DIR   = "exports"

# asset types the user can pick from -- keeping it simple, keeping it real
ASSET_TYPES  = ["Hardware", "Software", "Peripheral", "Network", "Other"]

# status options -- what state is this thing in right now
ASSET_STATUSES = ["Active", "Inactive", "Repair", "Retired", "Missing"]

# tabulate style for all our table output -- feels like a real tool this way
TABLE_STYLE  = "rounded_outline"


# ── Database setup ────────────────────────────────────────────────────────────
# sqlite3 said "no server required" and honestly? respect.

def get_connection() -> sqlite3.Connection:
    """Open (or create) the SQLite database. Returns a connection object."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row   # lets us access columns by name, not just index
    return conn


def init_db():
    """
    Create the assets table if it doesn't exist yet.
    Safe to call every startup -- IF NOT EXISTS means it won't wipe your data.
    rookie mistake avoided. you're welcome.
    """
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS assets (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL,
                type        TEXT    NOT NULL,
                location    TEXT    NOT NULL,
                status      TEXT    NOT NULL DEFAULT 'Active',
                notes       TEXT             DEFAULT '',
                date_added  TEXT    NOT NULL DEFAULT (date('now')),
                last_updated TEXT   NOT NULL DEFAULT (datetime('now'))
            )
        """)
        conn.commit()


# ── Helpers ───────────────────────────────────────────────────────────────────

def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def print_header(title: str):
    """Print a section header. Makes the menu look intentional, not like a school project."""
    width = 54
    print(f"\n{Fore.CYAN}{'─' * width}")
    print(f"  {title}")
    print(f"{'─' * width}{Style.RESET_ALL}\n")


def prompt(label: str, default: str = "") -> str:
    """
    Show a prompt with an optional default value.
    User can just hit Enter to accept the default -- quality of life feature.
    """
    default_hint = f" [{default}]" if default else ""
    val = input(f"  {Fore.WHITE}{label}{default_hint}: {Style.RESET_ALL}").strip()
    return val if val else default


def pick_from_list(label: str, options: list[str], default_index: int = 0) -> str:
    """
    Show a numbered list and let the user pick one.
    This is the pattern LinkedIn senior devs call 'good UX for CLI tools'. no cap.
    """
    print(f"\n  {Fore.WHITE}{label}:{Style.RESET_ALL}")
    for i, opt in enumerate(options, 1):
        marker = f"{Fore.GREEN}*{Style.RESET_ALL}" if i == default_index + 1 else " "
        print(f"  {marker} {i}. {opt}")

    while True:
        raw = input(f"\n  Enter number (default {default_index + 1}): ").strip()
        if not raw:
            return options[default_index]
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return options[int(raw) - 1]
        print(f"  {Fore.YELLOW}Please enter a number between 1 and {len(options)}{Style.RESET_ALL}")


def rows_to_table(rows) -> str:
    """
    Convert sqlite3.Row results into a pretty tabulate table.
    If rows is empty, returns a polite message instead of an empty grid.
    """
    if not rows:
        return f"  {Fore.YELLOW}No assets found.{Style.RESET_ALL}"

    data = [dict(r) for r in rows]
    headers = {
        "id":           "ID",
        "name":         "Name",
        "type":         "Type",
        "location":     "Location",
        "status":       "Status",
        "notes":        "Notes",
        "date_added":   "Added",
        "last_updated": "Updated",
    }
    # only show columns that are in the data
    cols = [k for k in headers if k in data[0]]
    table_data = [[row[c] for c in cols] for row in data]
    col_headers = [headers[c] for c in cols]

    return tabulate(table_data, headers=col_headers, tablefmt=TABLE_STYLE)


def status_color(status: str) -> str:
    """Colour-code the status field -- we love a visual hierarchy."""
    colors = {
        "Active":   Fore.GREEN,
        "Inactive": Fore.YELLOW,
        "Repair":   Fore.MAGENTA,
        "Retired":  Fore.RED,
        "Missing":  Fore.RED,
    }
    return f"{colors.get(status, '')}{status}{Style.RESET_ALL}"


# ── CRUD operations ───────────────────────────────────────────────────────────
# Create, Read, Update, Delete -- the four pillars of any real app.
# if you can do CRUD you can build anything. that's not an exaggeration.

def add_asset():
    """Interactively add a new asset to the database."""
    print_header("Add New Asset")

    name     = prompt("Asset name (e.g. Dell Latitude 5520, Windows 11 Pro)")
    if not name:
        print(f"  {Fore.RED}Name is required.{Style.RESET_ALL}")
        return

    atype    = pick_from_list("Asset type", ASSET_TYPES)
    location = prompt("Location (e.g. Server Room A, Desk 12, Remote)")
    if not location:
        print(f"  {Fore.RED}Location is required.{Style.RESET_ALL}")
        return

    status   = pick_from_list("Status", ASSET_STATUSES)
    notes    = prompt("Notes (optional)", default="")

    # write it to the database -- this is the moment fr
    with get_connection() as conn:
        cursor = conn.execute(
            """INSERT INTO assets (name, type, location, status, notes, date_added, last_updated)
               VALUES (?, ?, ?, ?, ?, date('now'), datetime('now'))""",
            (name, atype, location, status, notes),
        )
        conn.commit()
        asset_id = cursor.lastrowid

    print(f"\n  {Fore.GREEN}✓ Asset added with ID {asset_id}{Style.RESET_ALL}")
    print(f"    {name}  |  {atype}  |  {location}  |  {status_color(status)}\n")


def list_assets(filter_status: str = None, filter_type: str = None):
    """
    List all assets, optionally filtered by status or type.
    This is the 'vibe check' of the database -- show me what we got.
    """
    print_header("Asset List")

    query  = "SELECT id, name, type, location, status, date_added FROM assets WHERE 1=1"
    params = []

    if filter_status:
        query += " AND status = ?"
        params.append(filter_status)
    if filter_type:
        query += " AND type = ?"
        params.append(filter_type)

    query += " ORDER BY id ASC"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()

    print(rows_to_table(rows))

    if rows:
        print(f"\n  {Fore.CYAN}Total: {len(rows)} asset(s){Style.RESET_ALL}\n")


def search_assets():
    """
    Search assets by name, location, type, or status.
    Uses SQL LIKE so partial matches work -- type 'dell' and get all Dells.
    basically ctrl+F but for your entire asset database. iconic.
    """
    print_header("Search Assets")

    term = prompt("Search term (name, location, type, or status)")
    if not term:
        print(f"  {Fore.YELLOW}No search term entered.{Style.RESET_ALL}")
        return

    like = f"%{term}%"  # wrap in % for partial match -- SQL pattern matching

    with get_connection() as conn:
        rows = conn.execute(
            """SELECT id, name, type, location, status, date_added
               FROM assets
               WHERE name LIKE ?
                  OR location LIKE ?
                  OR type LIKE ?
                  OR status LIKE ?
               ORDER BY id ASC""",
            (like, like, like, like),
        ).fetchall()

    print(rows_to_table(rows))

    if rows:
        print(f"\n  {Fore.CYAN}Found: {len(rows)} result(s) for '{term}'{Style.RESET_ALL}\n")


def view_asset(asset_id: int = None):
    """
    Show the full detail record for a single asset including notes and timestamps.
    One row in the DB, all columns, no truncation. the whole story.
    """
    print_header("View Asset Detail")

    if asset_id is None:
        raw = prompt("Enter Asset ID")
        if not raw.isdigit():
            print(f"  {Fore.RED}Invalid ID.{Style.RESET_ALL}")
            return
        asset_id = int(raw)

    with get_connection() as conn:
        row = conn.execute("SELECT * FROM assets WHERE id = ?", (asset_id,)).fetchone()

    if not row:
        print(f"  {Fore.RED}Asset ID {asset_id} not found.{Style.RESET_ALL}")
        return

    # print as a vertical key-value table for readability
    fields = [
        ("ID",           row["id"]),
        ("Name",         row["name"]),
        ("Type",         row["type"]),
        ("Location",     row["location"]),
        ("Status",       status_color(row["status"])),
        ("Notes",        row["notes"] or "—"),
        ("Date Added",   row["date_added"]),
        ("Last Updated", row["last_updated"]),
    ]

    for label, value in fields:
        print(f"  {Fore.WHITE}{label:<14}{Style.RESET_ALL}  {value}")
    print()


def update_asset():
    """
    Update any field on an existing asset.
    Shows the current values so you know what you're changing -- we're not animals.
    """
    print_header("Update Asset")

    raw = prompt("Enter Asset ID to update")
    if not raw.isdigit():
        print(f"  {Fore.RED}Invalid ID.{Style.RESET_ALL}")
        return
    asset_id = int(raw)

    with get_connection() as conn:
        row = conn.execute("SELECT * FROM assets WHERE id = ?", (asset_id,)).fetchone()

    if not row:
        print(f"  {Fore.RED}Asset ID {asset_id} not found.{Style.RESET_ALL}")
        return

    print(f"\n  {Fore.CYAN}Current values (press Enter to keep){Style.RESET_ALL}\n")

    # pre-fill defaults with existing values -- UX that respects the user's time
    name     = prompt("Name",     default=row["name"])
    atype    = pick_from_list("Type", ASSET_TYPES,
                              default_index=ASSET_TYPES.index(row["type"])
                              if row["type"] in ASSET_TYPES else 0)
    location = prompt("Location", default=row["location"])
    status   = pick_from_list("Status", ASSET_STATUSES,
                              default_index=ASSET_STATUSES.index(row["status"])
                              if row["status"] in ASSET_STATUSES else 0)
    notes    = prompt("Notes",    default=row["notes"] or "")

    with get_connection() as conn:
        conn.execute(
            """UPDATE assets
               SET name=?, type=?, location=?, status=?, notes=?, last_updated=datetime('now')
               WHERE id=?""",
            (name, atype, location, status, notes, asset_id),
        )
        conn.commit()

    print(f"\n  {Fore.GREEN}✓ Asset {asset_id} updated successfully.{Style.RESET_ALL}\n")


def delete_asset():
    """
    Delete an asset by ID. Asks for confirmation because we are responsible adults.
    (or at least we pretend to be)
    """
    print_header("Delete Asset")

    raw = prompt("Enter Asset ID to delete")
    if not raw.isdigit():
        print(f"  {Fore.RED}Invalid ID.{Style.RESET_ALL}")
        return
    asset_id = int(raw)

    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, name, type, location FROM assets WHERE id = ?", (asset_id,)
        ).fetchone()

    if not row:
        print(f"  {Fore.RED}Asset ID {asset_id} not found.{Style.RESET_ALL}")
        return

    # show what we're about to delete so there are no surprises
    print(f"\n  {Fore.YELLOW}About to delete:{Style.RESET_ALL}")
    print(f"    ID {row['id']}  |  {row['name']}  |  {row['type']}  |  {row['location']}")

    confirm = input(f"\n  {Fore.RED}Type 'yes' to confirm deletion: {Style.RESET_ALL}").strip().lower()
    if confirm != "yes":
        print(f"  {Fore.YELLOW}Cancelled. Nothing was deleted.{Style.RESET_ALL}\n")
        return

    with get_connection() as conn:
        conn.execute("DELETE FROM assets WHERE id = ?", (asset_id,))
        conn.commit()

    print(f"\n  {Fore.GREEN}✓ Asset {asset_id} deleted.{Style.RESET_ALL}\n")


def export_csv():
    """
    Export ALL assets to a timestamped CSV file in the exports/ folder.
    Open it in Excel, share it with your manager, do whatever you want with it.
    we just provide the receipts. what you do with them is your business.
    """
    print_header("Export to CSV")

    os.makedirs(EXPORT_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath  = os.path.join(EXPORT_DIR, f"inventory_{timestamp}.csv")

    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM assets ORDER BY id ASC").fetchall()

    if not rows:
        print(f"  {Fore.YELLOW}No assets to export.{Style.RESET_ALL}\n")
        return

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "name", "type", "location", "status",
                         "notes", "date_added", "last_updated"])
        for row in rows:
            writer.writerow(list(row))

    print(f"  {Fore.GREEN}✓ Exported {len(rows)} asset(s) to:{Style.RESET_ALL}")
    print(f"    {Fore.YELLOW}{filepath}{Style.RESET_ALL}\n")


def show_summary():
    """
    Print a quick stats dashboard: total assets, breakdown by type and status.
    this is the kind of thing you screenshot for LinkedIn tbh.
    """
    print_header("Inventory Summary")

    with get_connection() as conn:
        total = conn.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
        by_type = conn.execute(
            "SELECT type, COUNT(*) as cnt FROM assets GROUP BY type ORDER BY cnt DESC"
        ).fetchall()
        by_status = conn.execute(
            "SELECT status, COUNT(*) as cnt FROM assets GROUP BY status ORDER BY cnt DESC"
        ).fetchall()

    print(f"  {Fore.CYAN}Total assets: {Fore.WHITE}{total}{Style.RESET_ALL}\n")

    if by_type:
        print(f"  {Fore.CYAN}By Type:{Style.RESET_ALL}")
        for row in by_type:
            bar_len = int((row["cnt"] / total) * 20) if total else 0
            bar = "█" * bar_len + "░" * (20 - bar_len)
            print(f"    {row['type']:<12}  {Fore.WHITE}{bar}{Style.RESET_ALL}  {row['cnt']}")

    print()
    if by_status:
        print(f"  {Fore.CYAN}By Status:{Style.RESET_ALL}")
        for row in by_status:
            print(f"    {status_color(row['status']):<30}  {row['cnt']}")
    print()


# ── Interactive menu ──────────────────────────────────────────────────────────
# the main event. the roman empire of this script.

MENU_OPTIONS = [
    ("1", "Add asset",          add_asset),
    ("2", "List all assets",    lambda: list_assets()),
    ("3", "Search assets",      search_assets),
    ("4", "View asset detail",  view_asset),
    ("5", "Update asset",       update_asset),
    ("6", "Delete asset",       delete_asset),
    ("7", "Export to CSV",      export_csv),
    ("8", "Summary dashboard",  show_summary),
    ("q", "Quit",               None),
]


def print_menu():
    print(f"\n{Fore.CYAN}{'─' * 54}")
    print(f"  IT Asset Inventory Tracker")
    print(f"{'─' * 54}{Style.RESET_ALL}")
    for key, label, _ in MENU_OPTIONS:
        key_str = f"{Fore.WHITE}[{key}]{Style.RESET_ALL}"
        print(f"  {key_str}  {label}")
    print()


def run_menu():
    """
    Main interactive loop. Keeps running until the user quits.
    This is what separates a script from a tool -- the loop that says 'i got you'.
    """
    print(f"\n{Fore.CYAN}{'═' * 54}")
    print(f"  IT Asset Inventory Tracker  |  {DB_FILE}")
    print(f"{'═' * 54}{Style.RESET_ALL}")

    while True:
        print_menu()
        choice = input(f"  {Fore.WHITE}Enter choice: {Style.RESET_ALL}").strip().lower()

        matched = False
        for key, _, fn in MENU_OPTIONS:
            if choice == key:
                matched = True
                if fn is None:
                    print(f"\n  {Fore.CYAN}Goodbye. Go ship something. 👋{Style.RESET_ALL}\n")
                    sys.exit(0)
                try:
                    fn()
                except KeyboardInterrupt:
                    print(f"\n  {Fore.YELLOW}Cancelled.{Style.RESET_ALL}")
                break

        if not matched:
            print(f"  {Fore.YELLOW}Invalid option. Try again.{Style.RESET_ALL}")


# ── CLI argument mode ─────────────────────────────────────────────────────────
# for when you want to skip the menu and just run one command directly
# great for scripts, cron jobs, or just flexing in a terminal recording

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="IT Asset Inventory Tracker — manage hardware/software assets from the CLI",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("add",     help="Add a new asset (interactive)")
    subparsers.add_parser("list",    help="List all assets")
    subparsers.add_parser("search",  help="Search assets by keyword")
    subparsers.add_parser("export",  help="Export all assets to CSV")
    subparsers.add_parser("summary", help="Show summary dashboard")

    view_p = subparsers.add_parser("view", help="View full detail for one asset")
    view_p.add_argument("id", type=int, nargs="?", help="Asset ID")

    update_p = subparsers.add_parser("update", help="Update an asset")
    delete_p = subparsers.add_parser("delete", help="Delete an asset")

    # list filters
    list_p = subparsers.add_parser("filter", help="List assets filtered by status or type")
    list_p.add_argument("--status", choices=ASSET_STATUSES, help="Filter by status")
    list_p.add_argument("--type",   choices=ASSET_TYPES,    help="Filter by type")

    return parser


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    init_db()  # make sure the DB and table exist before we do anything

    parser = build_parser()
    args   = parser.parse_args()

    command_map = {
        "add":     add_asset,
        "list":    lambda: list_assets(),
        "search":  search_assets,
        "export":  export_csv,
        "summary": show_summary,
        "view":    lambda: view_asset(args.id if hasattr(args, "id") else None),
        "update":  update_asset,
        "delete":  delete_asset,
        "filter":  lambda: list_assets(
            filter_status=getattr(args, "status", None),
            filter_type=getattr(args, "type", None),
        ),
    }

    if args.command and args.command in command_map:
        try:
            command_map[args.command]()
        except KeyboardInterrupt:
            print(f"\n  {Fore.YELLOW}Cancelled.{Style.RESET_ALL}\n")
    else:
        # no subcommand? drop into the interactive menu like a civilized human
        run_menu()


if __name__ == "__main__":
    main()
