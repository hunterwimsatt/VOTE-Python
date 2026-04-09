import copy
import uuid

class Gensym:
    """Utility to mimic Lisp's generate-symbol (gensym) behavior."""
    _counters = {}

    @classmethod
    def generate(cls, prefix: str) -> str:
        prefix = prefix.upper()
        if prefix not in cls._counters:
            cls._counters[prefix] = 1000
        cls._counters[prefix] += 1
        return f"{prefix}.{cls._counters[prefix]}"

def copy_command(db_manager):
    """
    Duplicates the currently selected items in the database.
    Corresponds to (defun copy_command ...)
    """
    # 1. Get current selection
    items_to_copy = db_manager.get_current_items()
    new_items = []

    for item in items_to_copy:
        # 2. Deep copy the instance
        new_item = copy.deepcopy(item)
        
        # 3. Generate a new unique symbol (e.g., MEMBER.1088)
        prefix = type(new_item).__name__.upper()
        new_item.symbol = Gensym.generate(prefix)
        
        # 4. Insert into the database
        db_manager.insert_item(new_item)
        
        # 5. Track update for undo history
        db_manager.push_update(new_item, "copy_command")
        new_items.append(new_item)

    # 6. Sort and Print
    db_manager.sort_db()
    for item in new_items:
        print(f"Copied: {item}") # Corresponds to print-header

    return new_items

def copy_undo(db_manager):
    """
    Returns a function that removes the copied items from the update log.
    Corresponds to (defun copy_undo ...)
    """
    items_copied = db_manager.get_current_items()
    
    def undo_action():
        for _ in items_copied:
            db_manager.pop_update()
            print("Removing copied item from update list.")
            
    return undo_action