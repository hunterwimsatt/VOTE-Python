import copy
import json
import datetime
import difflib
import ast
from pathlib import Path
from pol.dependency import DecisionDependencyTracker

class VOTEManager:
    """
    The central controller for the VOTE system.
    Translates logic from db_cmds.lisp, db_cmds2.lisp, and edit.lisp.
    """
    def __init__(self):
        self.databases = {}        # Map of name -> Database object
        self.current_db = None     # The active Database context
        self.undo_stack = []       # Global stack of undo procedures
        self.command_list = []     # List of available commands
        self.dependency_tracker = DecisionDependencyTracker(self)

    def get_current_items(self):
        """Returns the list of items currently selected in the active DB."""
        return self.current_db.current_items if self.current_db else []

    # --- Status Commands (Active, Delete, Lock, Pending, Completed) ---

    def set_status_command(self, status):
        items = self.get_current_items()
        if not items:
            print("No items selected.")
            return

        for item in items:
            current_status = getattr(item, 'status', item.get('status') if isinstance(item, dict) else "")
            if current_status == "Locked" and status != "Locked":
                print(f"Item {getattr(item, 'symbol', 'Unknown')} is locked. Cannot modify status.")
                continue

            self.push_update(item, 'status')
            
            if isinstance(item, dict):
                item['status'] = status
            else:
                item.status = status
            
            print(f"[{status}] {getattr(item, 'name', item.get('symbol', 'item'))}")

    # --- Database Navigation & Context ---

    def change_db_command(self, db_name=None):
        if not db_name:
            if self.current_db and self.current_db.parent:
                self.current_db = self.current_db.parent
                print(f"Moved to parent database: {self.current_db.name}")
            else:
                print("No parent database to switch to.")
            return

        target = self.databases.get(db_name.upper())
        if not target:
            matches = difflib.get_close_matches(db_name.upper(), self.databases.keys(), n=1)
            if matches:
                target = self.databases[matches[0]]
        
        if target:
            self.current_db = target
            print(f"Switched context to: {self.current_db.name}")
        else:
            print(f"Database '{db_name}' not found.")

    # --- Data Manipulation (Add, Edit, Move, Append, Expunge) ---

    def add_command(self, item_data):
        if not self.current_db: return
        self.current_db.insert_item(item_data)
        self.push_update(item_data, 'add_command')
        self.current_db.sort_db()
        print(f"Added item to {self.current_db.name}")

    def edit_command(self, field=None, *args):
        """
        Interactively edits a list-based field.
        Corresponds to (defun edit_command) and (defun edit-field).
        """
        if not field:
            print("Usage: edit <fieldname>")
            return

        items = self.get_current_items()
        if not items:
            print("No items selected.")
            return

        for item in items:
            is_dict = isinstance(item, dict)
            old_val = item.get(field) if is_dict else getattr(item, field, None)

            if not old_val:
                print(f"\n{field} field is empty. Nothing to edit.")
                continue
            if not isinstance(old_val, list):
                print(f"\n{field} field is not a list. Use an update or append command instead.")
                continue

            self.push_update(item, field)
            
            # Start the interactive loop
            new_val = self._edit_list_interactive(old_val, field)
            
            if is_dict:
                item[field] = new_val
            else:
                setattr(item, field, new_val)
            
            symbol_name = item.get('symbol') if is_dict else getattr(item, 'symbol', 'item')
            print(f"\nUpdated '{field}' for {symbol_name}.")

    def _edit_list_interactive(self, old_list, field_name):
        """
        Steps through a list and asks the user to modify it.
        Corresponds to (defun edit-item) and (defun prompt-edit-item).
        """
        new_list = []
        i = 0
        while i < len(old_list):
            val = old_list[i]
            print(f"\n{val} : Edit? ", end="")
            choice = input().strip().lower()
            
            if not choice or choice in ['n', 'ok']:
                # Keep the old item
                new_list.append(val)
                i += 1
            elif choice in ['d']:
                # Delete: skip it
                i += 1
            elif choice in ['y', 'r']:
                # Replace: prompt for new and skip old
                new_item = self._get_parsed_input(f"Enter new value for {field_name}: ")
                new_list.append(new_item)
                i += 1
            elif choice in ['i']:
                # Insert: prompt for new, add it, but do NOT increment i (so old is processed next)
                new_item = self._get_parsed_input(f"Enter new value to insert before this: ")
                new_list.append(new_item)
            elif choice in ['q']:
                # Quit: append the rest of the list and exit loop
                new_list.extend(old_list[i:])
                break
            else:
                print("\nY -- replace\nN or CR -- OK (keep)\nD -- delete\nI -- insert before\nQ -- quit")
                
        return new_list

    def _get_parsed_input(self, prompt):
        """Helper to parse raw input into python objects (like lists) if formatted as such."""
        raw_str = input(prompt).strip()
        try:
            if raw_str.startswith('[') or raw_str.startswith('('):
                return ast.literal_eval(raw_str)
        except (ValueError, SyntaxError):
            pass
        return raw_str

    def move_command(self, target_db_name):
        target_db = self.databases.get(target_db_name.upper())
        if not target_db:
            print(f"Target database {target_db_name} not found.")
            return

        items = list(self.get_current_items())
        for item in items:
            self.push_update(item, 'move_command', target_db)
            target_db.insert_item(item)
            if item in self.current_db.all_items:
                self.current_db.all_items.remove(item)
        
        self.current_db.sort_db()
        target_db.sort_db()
        print(f"Moved {len(items)} items to {target_db.name}")

    def append_command(self, field, value):
        items = self.get_current_items()
        for item in items:
            self.push_update(item, field)
            if isinstance(item, dict):
                current_val = item.get(field)
                if isinstance(current_val, list):
                    item[field].append(value)
                else:
                    item[field] = (current_val or "") + str(value)
            else:
                current_val = getattr(item, field, None)
                if isinstance(current_val, list):
                    current_val.append(value)
                else:
                    setattr(item, field, (current_val or "") + str(value))
        print(f"Appended value to {len(items)} items.")

    def expunge_command(self):
        if not self.current_db: return
        removed_count = self.current_db.remove_item(
            lambda x: (x.get('status') if isinstance(x, dict) else getattr(x, 'status', '')).lower() == 'deleted'
        )
        print(f"Expunged {removed_count} deleted items from {self.current_db.name}.")

    # --- Search & Filtering ---

    def and_command(self, *keywords):
        if not self.current_db: return
        
        results_sets = []
        for kw in keywords:
            matches = [
                it for it in self.current_db.all_items
                if kw.lower() in str(it).lower()
            ]
            results_sets.append(set(id(it) for it in matches))

        if results_sets:
            intersected_ids = set.intersection(*results_sets)
            selection = [it for it in self.current_db.all_items if id(it) in intersected_ids]
            self.current_db.set_current_items(selection)
            print(f"Conjunction found {len(selection)} items.")
        else:
            print("No items matched.")

    def display_command(self):
        """Displays formatted JSON of the currently selected items."""
        items = self.get_current_items()
        for item in items:
            # We use json.dumps for clean console output of the dictionaries
            print(json.dumps(item if isinstance(item, dict) else item.__dict__, indent=2))

    def headers_command(self):
        """Displays a summary list of currently selected items."""
        items = self.get_current_items()
        if not items:
            print("No items currently selected.")
            return
        for i, item in enumerate(items):
            name = item.get('name') if isinstance(item, dict) else getattr(item, 'name', None)
            symbol = item.get('symbol') if isinstance(item, dict) else getattr(item, 'symbol', 'Unknown')
            print(f"{i + 1}. {symbol} - {name or ''}")

    # --- Update & Undo Management ---

    def push_update(self, item, slot, target_db=None):
        root = self.current_db.find_root_db()
        timestamp = datetime.datetime.now().isoformat()
        root.update_list.append({
            "item": getattr(item, 'symbol', item.get('symbol') if isinstance(item, dict) else "unknown"),
            "slot": slot,
            "db": target_db.name if target_db else self.current_db.name,
            "time": timestamp
        })

        # Notify the tracker that underlying data has changed
        self.dependency_tracker.push_update(item, slot)
        
        # A full undo logic requires cloning the old state. For now, we stub it.
        def undo_action():
            print(f"Undo triggered for {slot}. (Full state-reversion pending class definitions)")
        self.undo_stack.append(undo_action)

    def clear_update_list(self, db):
        db.find_root_db().update_list = []

    def undo_command(self):
        if not self.undo_stack:
            print("Nothing to undo.")
            return
        undo_fn = self.undo_stack.pop()
        undo_fn()

    # --- Persistence ---

    def save_command(self):
        root = self.current_db.find_root_db()
        filepath = Path(root.data_file)
        
        print(f"Saving {root.name} to {filepath}...")
        
        data_to_save = {
            "metadata": {
                "last_saved": datetime.datetime.now().isoformat(),
                "description": f"VOTE Database: {root.name}"
            },
            "aliases": self._to_serializable(root.aliases),
            root.name.lower(): self._to_serializable(root.all_items)
        }

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data_to_save, f, indent=2)
        
        root.update_list = []
        print("Save successful.")

    def _to_serializable(self, value):
        if isinstance(value, (datetime.datetime, datetime.date)):
            return value.isoformat()

        if isinstance(value, dict):
            return {k: self._to_serializable(v) for k, v in value.items()}

        if isinstance(value, (list, tuple, set)):
            return [self._to_serializable(v) for v in value]

        if hasattr(value, '__dict__'):
            return {
                k: self._to_serializable(v)
                for k, v in value.__dict__.items()
                if not k.startswith('_')
            }

        return value