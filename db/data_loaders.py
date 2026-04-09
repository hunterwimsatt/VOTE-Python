import json
import datetime
from pathlib import Path
from db.database import Database
from db.models.bill import Bill
from db.models.decision import Decision
from db.models.district import District
from db.models.group import Group
from db.models.issue import Issue
from db.models.member import Member
from db.models.note import Note
from db.models.strategy import Strategy
from db.models.task import Task

MODEL_CLASS_MAP = {
    "BILLS": Bill,
    "DECISIONS": Decision,
    "DISTRICTS": District,
    "GROUPS": Group,
    "ISSUES": Issue,
    "MEMBERS": Member,
    "NOTES": Note,
    "STRATEGIES": Strategy,
    "TASKS": Task,
}

def load_json_file(filepath: Path) -> dict:
    """Helper utility to safely read a JSON file from the data directory."""
    if not filepath.exists():
        print(f"Warning: Data file not found at {filepath}")
        return {}
    raw_bytes = filepath.read_bytes()
    if not raw_bytes:
        print(f"Error: Empty JSON file at {filepath}")
        return {}

    encodings = ('utf-8-sig', 'utf-16', 'utf-16-le', 'utf-16-be')
    for encoding in encodings:
        try:
            text = raw_bytes.decode(encoding)
            return json.loads(text)
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue

    print(f"Error: Failed to decode JSON at {filepath}: unsupported encoding or malformed JSON")
    return {}

def parse_date(date_list):
    """
    Converts a [Month, Day, Year] list from JSON into a Python date object.
    Matches the logic of (list->date) in Lisp.
    """
    if not date_list or not isinstance(date_list, list) or len(date_list) < 3:
        return None
    try:
        # JSON format is [M, D, Y], Python date is (Y, M, D)
        return datetime.date(date_list[2], date_list[0], date_list[1])
    except (ValueError, IndexError):
        return None

def load_generic_db(data_dir: Path, filename: str, key: str, db_name: str, model_class=None) -> Database:
    """
    Loads a JSON file and initializes a Database object populated with its items.
    Also handles the 'aliases' field found in the Lisp headers.
    """
    data = load_json_file(data_dir / filename)
    items = data.get(key, [])
    
    # Instantiate the Database container
    db = Database(name=db_name, class_type=model_class)
    db.aliases = data.get('aliases', {})
    
    # Populate the database and trigger internal indexing
    for item in items:
        if model_class and isinstance(item, dict):
            db.insert_item(model_class(**item))
        else:
            db.insert_item(item)
    
    db.sort_db()
    print(f"Successfully initialized {db_name} database with {len(items)} records.")
    return db

def load_area_codes(data_dir: Path) -> dict:
    """
    Specialized loader for area code data.
    Returns lookup tables for numeric codes and state abbreviations.
    Matches the (ac-table) logic from Lisp.
    """
    area_code_path = data_dir / "areacode.json"
    if not area_code_path.exists():
        fallback_path = Path(__file__).parent / "areacode.json"
        area_code_path = fallback_path if fallback_path.exists() else area_code_path

    data = load_json_file(area_code_path)
    items = data.get('area_codes', [])
    
    ac_lookup = {}
    state_lookup = {}
    
    for item in items:
        # Logic to mimic Lisp's hash-table insertion
        code = item.get('ac')
        state = item.get('state') or item.get('ga')

        if code is None or not state:
            continue

        state = str(state).lower()
        
        # Numeric lookup
        ac_lookup[code] = item
        
        # State lookup (Lisp used 'push' to make a list of codes per state)
        if state not in state_lookup:
            state_lookup[state] = []
        state_lookup[state].append(item)
            
    print(f"Successfully loaded {len(items)} area codes into lookup tables.")
    return {"by_ac": ac_lookup, "by_state": state_lookup}

def initialize_system(data_directory: str = None) -> object:
    """
    Main factory function for the VOTE system.
    Loads all data files, builds the databases, and returns a VOTEManager instance.
    """
    from db.manager import VOTEManager
    
    # Determine the data path (defaults to db/data/ relative to this file)
    if data_directory is None:
        data_dir = Path(__file__).parent / "data"
    else:
        data_dir = Path(data_directory)

    print("--- Initializing VOTE Decision Support System ---")
    manager = VOTEManager()

    # List of datasets to initialize as Database objects
    # Tuple format: (JSON_FILENAME, JSON_ROOT_KEY, DB_OBJECT_NAME)
    registry = [
        ("bill.json", "bills", "BILLS"),
        ("district.json", "districts", "DISTRICTS"),
        ("group.json", "groups", "GROUPS"),
        ("issue.json", "issues", "ISSUES"),
        ("strategy.json", "strategies", "STRATEGIES"),
        ("task.json", "tasks", "TASKS"),
        ("member.json", "members", "MEMBERS")
    ]

    for filename, root_key, db_name in registry:
        db_instance = load_generic_db(
            data_dir,
            filename,
            root_key,
            db_name,
            model_class=MODEL_CLASS_MAP.get(db_name)
        )
        manager.databases[db_name] = db_instance

    # Load specialized Area Code lookup tables
    manager.area_codes = load_area_codes(data_dir)

    # Set initial context (Start at BILLS by default, similar to dbase logic)
    manager.current_db = manager.databases.get("BILLS")

    try:
        from gen.load_gen import init_gen
        from pol.generation import generate_decision_explanation
        manager.gen = init_gen()
        manager.generate_decision_explanation = generate_decision_explanation
    except Exception:
        manager.gen = {"modules": [], "status": "not-initialized"}

    try:
        from qbc import init_qbc
        manager.qbc = init_qbc()
    except Exception:
        manager.qbc = None

    print("--- VOTE System Ready ---\n")
    return manager

if __name__ == "__main__":
    # Test boot
    vote_system = initialize_system()
    if vote_system.current_db:
        print(f"Current Context: {vote_system.current_db.name}")