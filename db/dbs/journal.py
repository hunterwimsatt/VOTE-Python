from dataclasses import dataclass, field
from typing import Any, List, Optional, Callable

from db.dbs.task import (
    coerce_ctime,
    coerce_date,
    date_before,
    date_equal,
    make_ctime,
    time_before,
    time_equal,
)
from utils import current_date as util_current_date

# =====================================================================
# STUBS: These functions and classes are referenced in the Lisp code 
# but defined elsewhere. You will likely import these from your base 
# database or utility modules.
# =====================================================================
def generate_symbol(prefix: str) -> str: pass
def prompted_string_input(prompt: str) -> str: pass
def prompted_list_input(prompt: str) -> List[str]: pass
def prompted_string_list_input(prompt: str) -> List[str]: pass
def prompted_date_input(prompt: str) -> Any: pass
def prompted_time_input(prompt: str) -> Any: pass
def make_db() -> Any: pass
def init_db(db_instance: Any) -> None: pass


def current_date() -> Any:
    return util_current_date()


def coerce_time(t: Any) -> Any:
    return coerce_ctime(t)

# =====================================================================
# Journal Structure
# =====================================================================

@dataclass
class Journal:
    """
    Journal structure type representing a scheduled engagement or record.
    """
    symbol: Optional[str] = None          # unique atomic identifier
    subject: Optional[str] = None         # text header (string)
    resources: Optional[str] = None       # resources needed
    time: Optional[Any] = None            # time of engagement
    date_due: Optional[Any] = None        # date due
    client: Optional[str] = None          # person requesting journal
    agent: Optional[str] = None           # person performing journal
    keywords: List[str] = field(default_factory=list) # keys for indexing db table
    remarks: List[str] = field(default_factory=list)  # text remarks
    index: Optional[int] = None           # order in schedule
    status: Optional[str] = None          # Open, Pending, Closed (string)
    date_open: Optional[Any] = None       # date opened
    date_closed: Optional[Any] = None     # date closed
    current_flag: bool = False            # True if selected, else False
    db: Optional[Any] = None              # recursive db slot (child database)

    def get_id(self) -> Optional[str]:
        return self.symbol

    def pretty_print(self) -> None:
        """Prints the fields of the journal conditionally."""
        no_pp = self.no_pp_fields()
        
        # We iterate over the fields of the dataclass
        for field_name, field_value in self.__dict__.items():
            if field_value is None or field_name in no_pp:
                continue
                
            if field_name == 'db':
                print(f"\nDb: \t\t\t{field_value}")
            elif field_name == 'remarks':
                print("\nRemarks:")
                for remark in field_value:
                    print(f"\n{remark}")
            else:
                # Capitalize field name and format with basic tabulation
                print(f"\n{field_name.capitalize()}: \t\t\t{field_value}")

    def __lt__(self, other: 'Journal') -> bool:
        """
        Equivalent to the inorder? Lisp method. 
        Defines how two journals are compared/sorted.
        """
        if not isinstance(other, Journal):
            return NotImplemented

        date1, date2 = coerce_date(self.date_due), coerce_date(other.date_due)
        time1, time2 = coerce_time(self.time), coerce_time(other.time)
        status1, status2 = self.status, other.status

        if date_before(date1, date2):
            return True
        if date_equal(date1, date2):
            if time_before(time1, time2):
                return True
            if time_equal(time1, time2) and status1 and status2:
                # Assuming status comparison falls back to alphabetical or predefined logic
                return status1 < status2 
        return False

    def print_header(self) -> str:
        """Returns a single-line summary of the journal."""
        status_char = self.status[0].upper() if self.status else ' '
        if status_char in ['A', 'O']:
            status_char = ' '
        elif status_char == 'P':
            status_char = '/'

        flag = "*" if self.current_flag else " "
        has_db = "db" if self.db else "  "
        idx = str(self.index) if self.index is not None else "None"
        
        d_due = str(self.date_due) if self.date_due else ""
        t_due = str(self.time) if self.time else ""
        db_name = f"{self.db.name}: " if hasattr(self.db, 'name') else ""
        
        # Formatting heavily depends on column widths; this approximates the Lisp formatting.
        return f"\n{status_char} {flag}{has_db} {idx.ljust(8)}{d_due.ljust(11)}{t_due.ljust(7)}{db_name}{self.subject}"

    def print_hc(self, indent: str = "") -> None:
        """Hierarchical print, recursively printing child databases if they exist."""
        status_char = self.status[0].upper() if self.status else ' '
        if status_char in ['A', 'O']:
            status_char = ' '
        elif status_char == 'P':
            status_char = '/'

        flag = "*" if self.current_flag else " "
        has_db = "db" if self.db else "  "
        idx = str(self.index) if self.index is not None else "None"
        
        d_due = str(self.date_due) if self.date_due else ""
        t_due = str(self.time) if self.time else ""
        db_name = f"{self.db.name}: " if hasattr(self.db, 'name') else ""

        line = f"\n{status_char} {flag}    {has_db} {idx.ljust(8)}{d_due.ljust(11)}{t_due.ljust(7)}{indent}{db_name}{self.subject}"
        print(line, end="")

        if self.db and hasattr(self.db, 'all_items'):
            for item in self.db.all_items():
                item.print_hc(indent + "  ")

    def __str__(self) -> str:
        """Equivalent to the 'print' handler."""
        return f"#<Journal {id(self)} Status: {self.status}>"

    def input_prototype(self, slot_id: str) -> Callable[[], Any]:
        """Returns a function to prompt the user for initial input for a specific field."""
        prototypes = {
            'symbol': lambda: generate_symbol('journal'),
            'status': lambda: "Active",
            'subject': lambda: prompted_string_input("Subject: "),
            'date_open': lambda: current_date(),
            'date_due': lambda: current_date(),
            'keywords': lambda: prompted_list_input("Keywords: "),
            'remarks': lambda: prompted_string_list_input("Remarks: ")
        }
        return prototypes.get(slot_id, lambda: None)

    def update_prototype(self, slot_id: str) -> Callable[[], Any]:
        """Returns a function to prompt the user for updated input for a specific field."""
        prototypes = {
            'status': lambda: prompted_string_input("Status: ").capitalize(),
            'subject': lambda: prompted_string_input("Subject: "),
            'resources': lambda: prompted_string_input("Resources: "),
            'remarks': lambda: prompted_string_list_input("Remarks: "),
            'date_open': lambda: prompted_date_input("Date-open: "),
            'date_due': lambda: prompted_date_input("Date-due: "),
            'time': lambda: prompted_time_input("Time: "),
            'date_closed': lambda: prompted_date_input("Date-closed: "),
            'client': lambda: prompted_string_input("Client: "),
            'agent': lambda: prompted_string_input("Agent: "),
            'keywords': lambda: prompted_list_input("Keywords: "),
            'db': lambda: prompted_string_input("Db: ")
        }
        return prototypes.get(slot_id, lambda: None)

    @staticmethod
    def no_pp_fields() -> List[str]:
        return ['index', 'current_flag']

    @staticmethod
    def no_print_readable_fields() -> List[str]:
        return ['index', 'current_flag']

    @staticmethod
    def table_index_fields() -> List[str]:
        return ['keywords', 'subject', 'agent', 'client']


# =====================================================================
# Master Schedule of Journals Initialization
# =====================================================================

if __name__ == "__main__":
    # In Lisp, this is set as a global variable. In Python, you might want to 
    # handle this in a dedicated application startup file, but it maps here.
    
    journal_db = make_db()
    
    journal_db.data_file = "~/t/db/data/journal"
    journal_db.name = "journal"
    journal_db.prompt = "JOURNAL> "
    journal_db.struct = Journal  # Passing the class reference itself as the stype
    journal_db.print_file = "~/t/db/data/journal.print"
    
    # Mapping commands to tuples of alternate command strings
    journal_db.commands = {
        'agent': ('agent',),
        'client': ('client',),
        'date-closed': ('date-closed', 'closed'),
        'date-due': ('date-due', 'due'),
        'date-open': ('date-open', 'open'),
        'remarks': ('remarks', 'text'),
        'resources': ('resources', 'res'),
        'status': ('status', 'st'),
        'subject': ('subject', 'subj'),
        'time': ('time',),
        'keywords': ('keywords', 'keys'),
        'db': ('db',)
    }
    
    init_db(journal_db)