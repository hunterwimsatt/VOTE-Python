from dataclasses import dataclass, field
from typing import Any, List, Optional, Callable

from utils import current_date as util_current_date
from utils import filter_out
from utils import read_string_to_list as util_read_string_to_list

# =====================================================================
# STUBS: These functions and classes are referenced in the Lisp code 
# but defined elsewhere. You will need to import these.
# =====================================================================
def generate_symbol(prefix: str) -> str: pass
def current_date() -> Any: pass
def prompted_string_input(prompt: str) -> str: pass
def prompted_list_input(prompt: str) -> List[str]: pass
def prompted_string_list_input(prompt: str) -> List[str]: pass
def prompted_date_input(prompt: str) -> Any: pass
def prompted_symbol_input(prompt: str) -> str: pass
def make_db() -> Any: pass
def init_db(db_instance: Any) -> None: pass
def make_note() -> Any: pass
def input_values(obj: Any) -> Any: pass


def current_date() -> Any:
    return util_current_date()


def filter_name_parts(name_parts: List[str], stop_table: Any) -> List[str]:
    blocked = set(stop_table or [])
    return filter_out(name_parts, lambda part: part in blocked)


def read_string_to_list(s: str) -> List[str]:
    return util_read_string_to_list(s)

# Assuming a global or imported stop_table exists for name filtering
STOP_TABLE = [] 

# =====================================================================
# Location Structure
# =====================================================================

@dataclass
class Location:
    """
    Location structure type representing an address and associated info.
    """
    persons: List[str] = field(default_factory=list) # list of people at this address
    phone: Optional[str] = None                      # string
    type: Optional[str] = None                       # symbol (home, work, email)
    symbol: Optional[str] = None                     # id / gensym
    address: List[str] = field(default_factory=list) # list of strings

# =====================================================================
# Person (Pers) Structure
# =====================================================================

@dataclass
class Pers:
    """
    Person structure type representing an individual in the database.
    """
    index: Optional[int] = None           # required field for db
    current_flag: bool = False            # required field for db
    status: Optional[str] = None          # required field for db
    db: Optional[Any] = None              # required field for db
    date_open: Optional[Any] = None       # required field for db
    date_closed: Optional[Any] = None     # required field for db
    
    # discretionary fields:
    symbol: Optional[str] = None          # id / gensym
    name: Optional[str] = None            # string
    fname: Optional[str] = None           # symbol/string
    lname: Optional[str] = None           # symbol/string
    keywords: List[str] = field(default_factory=list) # list of symbols
    schedule: Optional[Any] = None        # schedule of tasks associated with this person
    phone: Optional[str] = None           # phone number
    fax: Optional[str] = None             # fax number
    address: List[str] = field(default_factory=list)  # list of locations (strings/Location objects)
    remarks: List[str] = field(default_factory=list)  # text remarks
    notes: List[Any] = field(default_factory=list)    # list of remarks/Note objects

    def __str__(self) -> str:
        """Equivalent to the 'print' handler."""
        return f"#<Person ({id(self)}) {self.name}>"

    def get_sort_key(self) -> str:
        """
        Extracts first and last name from the full name if they are missing,
        then returns a concatenated sort key (LastFirst).
        """
        if not self.fname or not self.lname:
            # Replicates the (filter (read-string->list ...) stop-table) logic
            name_parts = read_string_to_list(self.name or "")
            filtered_names = filter_name_parts(name_parts, STOP_TABLE)
            
            if filtered_names:
                self.fname = filtered_names[0]
                self.lname = filtered_names[-1]

        f_str = str(self.fname) if self.fname else ""
        l_str = str(self.lname) if self.lname else ""
        
        return f"{l_str}{f_str}"

    def __lt__(self, other: 'Pers') -> bool:
        """
        Equivalent to the inorder? Lisp method.
        """
        if not isinstance(other, Pers):
            return NotImplemented
        return self.get_sort_key() < other.get_sort_key()

    def get_id(self) -> str:
        """Equivalent to the 'id' handler."""
        if self.symbol is None:
            self.symbol = generate_symbol('pers')
        return self.symbol

    def print_readable2(self) -> str:
        return f"\n({self.fname} {self.lname})"

    def print_header(self) -> str:
        """Returns a single-line summary of the person."""
        status_char = self.status[0].upper() if self.status else ' '
        if status_char in ['A', 'O']:
            status_char = ' '
        elif status_char == 'P':
            status_char = '/'

        flag = "*" if self.current_flag else " "
        has_db = "db" if self.db else "  "
        idx = str(self.index) if self.index is not None else "None"
        db_name = f"{self.db.name}: " if hasattr(self.db, 'name') else ""
        phone = self.phone if self.phone else ""
        
        # Formatting approximation
        return f"\n{status_char} {flag}{has_db} {idx.ljust(8)}{db_name}{str(self.name).ljust(40)}{phone}"

    def print_hc(self) -> None:
        """Hierarchical print representation."""
        print(f"{str(self.name).ljust(30)}{self.phone or ''}")
        if self.fax:
            print(f"  FAX: {self.fax}")
        if self.keywords:
            print(f"  {self.keywords}")
        if self.address:
            for addr in self.address:
                print(f"  {addr}")

    def pretty_print(self) -> None:
        """Prints the fields of the person conditionally."""
        no_pp = self.no_pp_fields()
        
        for field_name, field_value in self.__dict__.items():
            if field_value is None or field_name in no_pp:
                continue
                
            if field_name == 'db':
                print(f"\nDb: \t\t\t{field_value}")
            elif field_name == 'notes':
                print("\nNotes: \t\t\t********")
                for note in field_value:
                    if hasattr(note, 'pretty_print'):
                        note.pretty_print()
                    else:
                        print(note)
            elif field_name in ['remarks', 'address']:
                print(f"\n{field_name.capitalize()}:")
                for item in field_value:
                    print(f"\t\t\t{item}")
            else:
                print(f"\n{field_name.capitalize()}: \t\t\t{field_value}")

    def input_prototype(self, slot_id: str) -> Callable[[], Any]:
        """Returns a function to prompt the user for initial input."""
        prototypes = {
            'symbol': lambda: generate_symbol('pers'),
            'status': lambda: "Active",
            'name': lambda: prompted_string_input("Name: "),
            'phone': lambda: prompted_string_input("Phone: "),
            'keywords': lambda: prompted_list_input("Keywords: "),
            'address': lambda: prompted_string_list_input("Address: "),
            'date_open': lambda: current_date()
        }
        return prototypes.get(slot_id, lambda: None)

    def update_prototype(self, slot_id: str) -> Callable[[], Any]:
        """Returns a function to prompt the user for updated input."""
        prototypes = {
            'status': lambda: prompted_string_input("Status: ").capitalize(),
            'name': lambda: prompted_string_input("Name: "),
            'remarks': lambda: prompted_string_list_input("Remarks: "),
            'address': lambda: prompted_string_list_input("Address: "),
            'date_open': lambda: prompted_date_input("Date-open: "),
            'date_closed': lambda: prompted_date_input("Date-closed: "),
            'phone': lambda: prompted_string_input("Phone: "),
            'fax': lambda: prompted_string_input("FAX: "),
            'db': lambda: prompted_string_input("Db: "),
            'fname': lambda: prompted_symbol_input("First name: "),
            'lname': lambda: prompted_symbol_input("Last name: "),
            'keywords': lambda: prompted_list_input("Keywords: "),
            'schedule': lambda: prompted_string_input("Schedule: "),
            # Assuming make_note() returns an object and input_values() populates it
            'notes': lambda: [input_values(make_note())] + self.notes
        }
        return prototypes.get(slot_id, lambda: None)

    @staticmethod
    def no_pp_fields() -> List[str]:
        return ['index', 'current_flag']

    @staticmethod
    def no_print_readable_fields() -> List[str]:
        return ['index', 'current_flag', 'fname', 'lname']

    @staticmethod
    def table_index_fields() -> List[str]:
        return ['name', 'keywords']


# =====================================================================
# Master Data Base of People Initialization
# =====================================================================

if __name__ == "__main__":
    pers_db = make_db()
    
    pers_db.data_file = "~/t/db/data/pers"
    pers_db.name = "pers"
    pers_db.prompt = "PERS> "
    pers_db.struct = Pers 
    pers_db.print_file = "~/t/db/data/pers.print"
    
    pers_db.commands = {
        'date-open': ('date-open', 'open'),
        'remarks': ('remarks', 'text'),
        'notes': ('notes', 'note'),
        'status': ('status', 'st'),
        'db': ('db',),
        'name': ('name',),
        'fname': ('first', 'fname'),
        'lname': ('last', 'lname'),
        'keywords': ('keywords', 'keys', 'key'),
        'schedule': ('schedule',),
        'address': ('address',),
        'phone': ('phone',),
        'fax': ('fax',)
    }
    
    init_db(pers_db)