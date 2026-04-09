from typing import Any, List, Optional, Callable

from utils import copy_instance as util_copy_instance
from utils import current_date as util_current_date

# =====================================================================
# STUBS: External functions and utilities
# =====================================================================
def generate_symbol(prefix: str) -> str: pass
def prompted_string_input(prompt: str) -> str: pass
def prompted_list_input(prompt: str) -> List[str]: pass
def prompted_string_list_input(prompt: str) -> List[str]: pass
def prompted_date_input(prompt: str) -> Any: pass


def current_date() -> Any:
    return util_current_date()


def capitalize(s: str) -> str:
    return s.capitalize() if isinstance(s, str) else str(s).capitalize()

# =====================================================================
# Record Class
# =====================================================================

class Record:
    """Generic record for database"""
    
    def __init__(self):
        self.index: Optional[int] = None
        self.status: str = "Active"
        self.date_open: Optional[Any] = None
        self.date_closed: Optional[Any] = None
        self.current_flag: Optional[bool] = None # Lisp typed as symbol, bool makes sense here
        self.symbol: Optional[str] = None        # unique atomic identifier
        self.subject: Optional[str] = None       # text header
        self.keywords: List[str] = []
        self.remarks: List[str] = []             # textual comments
        self.db: Optional[Any] = None            # recursive db slot (alias: item_db)

    def get_id(self) -> str:
        """Equivalent to (defmethod id ...)"""
        return self.symbol

    def input_prototype(self, slot: str) -> Callable[[], Any]:
        """Provides default initialization prompts based on slot name."""
        prototypes = {
            'symbol': lambda: generate_symbol(self.__class__.__name__),
            'subject': lambda: prompted_string_input("Subject: "),
            'status': lambda: "Active",
            'date_open': lambda: current_date()
        }
        return prototypes.get(slot, lambda: None)

    def update_prototype(self, slot: str) -> Callable[[], Any]:
        """Provides update prompts based on slot name."""
        prototypes = {
            'status': lambda: capitalize(prompted_string_input("Status: ")),
            'date_open': lambda: prompted_date_input("Date-open: "),
            'date_closed': lambda: prompted_date_input("Date-closed: "),
            'subject': lambda: prompted_string_input("Subject: "),
            'remarks': lambda: prompted_string_list_input("Remarks: "),
            'keywords': lambda: prompted_list_input("Keywords: "),
            'db': lambda: prompted_string_input("Db: ")
        }
        return prototypes.get(slot, lambda: None)

    @classmethod
    def all_the_slots(cls) -> List[str]:
        return ['index', 'status', 'date_open', 'date_closed', 'current_flag', 
                'symbol', 'subject', 'remarks', 'keywords', 'db']

    @classmethod
    def no_pp_fields(cls) -> List[str]:
        return ['index', 'current_flag']

    @classmethod
    def no_print_readable_fields(cls) -> List[str]:
        return ['index', 'current_flag']

    @classmethod
    def table_index_fields(cls) -> List[str]:
        return ['subject', 'keywords', 'symbol']

    def print_header(self, *args) -> None:
        """Equivalent to print-header."""
        status_char = self.status[0] if self.status else ' '
        if status_char in ['A', 'O']:
            status_char = ' '
        elif status_char == 'P':
            status_char = '/'

        flag = "*" if self.current_flag else " "
        has_db = "db" if self.db else "  "
        idx = str(self.index) if self.index is not None else "None"
        
        print(f"\n{status_char} {flag}{has_db} {idx.ljust(8)}", end="")

    def pretty_print(self) -> None:
        """Iterates over slots and prints them conditionally."""
        no_pp = self.no_pp_fields()
        
        for slot in self.all_the_slots():
            val = getattr(self, slot, None)
            
            if val is None or slot in no_pp:
                continue
                
            if slot == 'db':
                print(f"\nDb: \t\t\t")
                # Equivalent to print-object
                print(val) 
                
            elif slot == 'remarks':
                print("\nRemarks:")
                for string in val:
                    print(f"\n{string}")
                    
            else:
                print(f"\n{slot.capitalize()}: \t\t\t")
                # In Python, calling pretty_print on child objects is tricky 
                # unless we know they implement it. We check here.
                if hasattr(val, 'pretty_print'):
                    val.pretty_print()
                else:
                    print(val)

    def print_readable(self) -> str:
        """Generates a string representation of code to reconstruct the object."""
        # Note: Lisp generated code to evaluate. Python generally relies on 
        # repr() or serialization libraries (like pickle/json). 
        # I am mimicking the Lisp string building here, adapted for Python syntax.
        
        obj_id = self.get_id()
        class_name = self.__class__.__name__
        
        output = [f"\n{obj_id} = {class_name}()"]
        
        for slot in self.all_the_slots():
            val = getattr(self, slot, None)
            
            if val is None or slot in self.no_print_readable_fields():
                continue
                
            # The Lisp code had a "figure out what to do here" comment for 'db' and 'remarks'
            # Here is a generic setter for Python
            if hasattr(val, 'print_readable'):
                val_str = val.print_readable()
            elif isinstance(val, str):
                val_str = f"'{val}'"
            else:
                val_str = str(val)
                
            output.append(f"{obj_id}.{slot} = {val_str}")
            
        return "\n".join(output)

    # =====================================================================
    # Status Predicates
    # =====================================================================
    
    def is_open(self) -> bool:
        return not self.is_closed()

    def is_closed(self) -> bool:
        return self.status == "Completed"

    def is_pending(self) -> bool:
        return self.status == "Pending"

    def is_active(self) -> bool:
        return self.status == "Active"

    def is_deleted(self) -> bool:
        return self.status == "Deleted"

    def copy_instance(self) -> 'Record':
        """Equivalent to (copy-instance self). Uses standard library copy."""
        return util_copy_instance(self)

# =====================================================================
# Module Variables
# =====================================================================

RECORD_DB_COMMANDS = {
    'date_closed': ('date_closed', 'closed'),
    'date_open': ('date_open', 'open'),
    'remarks': ('remarks', 'text'),
    'status': ('status', 'st'),
    'subject': ('subject', 'subj'),
    'keywords': ('keywords', 'keys'),
    'db': ('db',)
}