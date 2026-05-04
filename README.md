# CLI Inventory Tracker

A menu-driven command-line app to track IT hardware and software assets.  
Stores everything in a local SQLite database. Exports to CSV. Runs anywhere Python runs.

---

## Project Structure

```
cli-inventory-tracker/
├── inventory.py        # main script — run this
├── inventory.db        # SQLite database (auto-created on first run)
├── requirements.txt    # colorama + tabulate
├── exports/
│   └── inventory_YYYYMMDD_HHMMSS.csv   # CSV exports go here
└── README.md
```

---

## Setup

```cmd
python -m venv venv
venv\Scripts\activate.bat
pip install -r requirements.txt
```

---

## Usage

### Interactive menu (recommended)

```cmd
python inventory.py
```

```
══════════════════════════════════════════════════════
  IT Asset Inventory Tracker  |  inventory.db
══════════════════════════════════════════════════════

  [1]  Add asset
  [2]  List all assets
  [3]  Search assets
  [4]  View asset detail
  [5]  Update asset
  [6]  Delete asset
  [7]  Export to CSV
  [8]  Summary dashboard
  [q]  Quit
```

### Direct commands (skip the menu)

```cmd
python inventory.py add          # add a new asset
python inventory.py list         # list everything
python inventory.py search       # search by keyword
python inventory.py view         # view one asset's full detail
python inventory.py update       # update an asset
python inventory.py delete       # delete an asset
python inventory.py export       # export all to CSV
python inventory.py summary      # dashboard: counts by type and status
python inventory.py filter --status Active --type Hardware
```

---

## What it looks like

### Asset list

```
╭────┬──────────────────────────┬──────────┬──────────────┬──────────┬────────────╮
│ ID │ Name                     │ Type     │ Location     │ Status   │ Added      │
├────┼──────────────────────────┼──────────┼──────────────┼──────────┼────────────┤
│  1 │ Dell Latitude 5520       │ Hardware │ Desk 12      │ Active   │ 2026-04-10 │
│  2 │ Windows 11 Pro           │ Software │ Desk 12      │ Active   │ 2026-04-10 │
│  3 │ Cisco Switch 24-Port     │ Network  │ Server Room  │ Active   │ 2026-04-10 │
│  4 │ HP LaserJet M404         │ Periph.  │ Floor 2      │ Repair   │ 2026-04-11 │
│  5 │ Old Dell OptiPlex 780    │ Hardware │ Storage      │ Retired  │ 2026-04-11 │
╰────┴──────────────────────────┴──────────┴──────────────┴──────────┴────────────╯
```

### Summary dashboard

```
  Total assets: 5

  By Type:
    Hardware      ████████████░░░░░░░░  2
    Software      ██████░░░░░░░░░░░░░░  1
    Network       ██████░░░░░░░░░░░░░░  1
    Peripheral    ██████░░░░░░░░░░░░░░  1

  By Status:
    Active     3
    Repair     1
    Retired    1
```

### CSV export

```
id,name,type,location,status,notes,date_added,last_updated
1,Dell Latitude 5520,Hardware,Desk 12,Active,Assigned to J. Smith,2026-04-10,2026-04-10 14:23:01
2,Windows 11 Pro,Software,Desk 12,Active,License key in vault,2026-04-10,2026-04-10 14:23:45
```

---

## Database schema

```sql
CREATE TABLE assets (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT    NOT NULL,
    type         TEXT    NOT NULL,       -- Hardware, Software, Peripheral, Network, Other
    location     TEXT    NOT NULL,
    status       TEXT    NOT NULL DEFAULT 'Active',  -- Active, Inactive, Repair, Retired, Missing
    notes        TEXT             DEFAULT '',
    date_added   TEXT    NOT NULL DEFAULT (date('now')),
    last_updated TEXT    NOT NULL DEFAULT (datetime('now'))
)
```

---

## What to say in an interview

> "It's a menu-driven CLI built around Python's built-in `sqlite3` module — no ORM, just raw parameterised queries to prevent SQL injection. I used `tabulate` for pretty-printed table output and `argparse` subparsers so it works both as an interactive menu and as a scriptable command. The `row_factory = sqlite3.Row` pattern lets me access columns by name instead of index, which keeps the code readable. Asset types and statuses are validated at the prompt level before they ever touch the database."

---

## Possible extensions

- Add a `--json` output flag alongside CSV
- Add an `import` command to bulk-load assets from a CSV file
- Add a `history` table to track all changes to each asset (audit log)
- Build a Flask front end on top of this (connects directly to project 04)