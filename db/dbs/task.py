from typing import Any, List, Optional, Callable
from datetime import date as pydate
from datetime import datetime, time as pytime

from db.dbs.record import Record, RECORD_DB_COMMANDS
from utils import VoteDate
from utils import current_date as util_current_date
from utils import list_to_date

# =====================================================================
# STUBS: External functions and globals
# =====================================================================
def today() -> VoteDate:
    return util_current_date()


def make_ctime() -> pytime:
    return datetime.now().time().replace(microsecond=0)


def coerce_date(d: Any) -> VoteDate:
    if isinstance(d, VoteDate):
        return d
    if isinstance(d, datetime):
        return VoteDate(month=d.month, day=d.day, year=d.year)
    if isinstance(d, pydate):
        return VoteDate(month=d.month, day=d.day, year=d.year)
    if isinstance(d, (list, tuple)) and len(d) >= 3:
        return list_to_date((int(d[0]), int(d[1]), int(d[2])))
    if isinstance(d, str):
        d = d.strip()
        if "/" in d:
            month, day, year = d.split("/")
            return VoteDate(month=int(month), day=int(day), year=int(year))
        if "-" in d:
            year, month, day = d.split("-")
            return VoteDate(month=int(month), day=int(day), year=int(year))
    return today()


def coerce_ctime(t: Any) -> pytime:
    if isinstance(t, pytime):
        return t
    if isinstance(t, datetime):
        return t.time().replace(microsecond=0)
    if isinstance(t, (list, tuple)) and len(t) >= 2:
        hour = int(t[0])
        minute = int(t[1])
        second = int(t[2]) if len(t) > 2 else 0
        return pytime(hour=hour, minute=minute, second=second)
    if isinstance(t, str):
        parts = [int(part) for part in t.strip().split(":") if part]
        if len(parts) >= 2:
            return pytime(hour=parts[0], minute=parts[1], second=parts[2] if len(parts) > 2 else 0)
    return make_ctime()


def date_before(d1: Any, d2: Any) -> bool:
    left = coerce_date(d1)
    right = coerce_date(d2)
    return (left.year, left.month, left.day) < (right.year, right.month, right.day)


def date_equal(d1: Any, d2: Any) -> bool:
    left = coerce_date(d1)
    right = coerce_date(d2)
    return (left.year, left.month, left.day) == (right.year, right.month, right.day)


def time_before(t1: Any, t2: Any) -> bool:
    left = coerce_ctime(t1)
    right = coerce_ctime(t2)
    return (left.hour, left.minute, left.second) < (right.hour, right.minute, right.second)


def time_equal(t1: Any, t2: Any) -> bool:
    left = coerce_ctime(t1)
    right = coerce_ctime(t2)
    return (left.hour, left.minute, left.second) == (right.hour, right.minute, right.second)
def prompted_date_input(prompt: str) -> Any: pass
def prompted_time_input(prompt: str) -> Any: pass
def prompted_string_input(prompt: str) -> str: pass
def make_db() -> Any: pass
def init_db(db_instance: Any) -> None: pass

# =====================================================================
# Task Class
# =====================================================================

class Task(Record):
    """Task Class - inherits from Record"""

    def __init__(self):
        super().__init__()
        self.time: Optional[Any] = None       # time of engagement (alias: task-time)
        self.date_due: Optional[Any] = None   # date due
        self.client: Optional[str] = None     # person requesting task
        self.agent: Optional[str] = None      # person performing task

    @classmethod
    def all_the_slots(cls) -> List[str]:
        """Combines Task slots with Record slots."""
        return ['time', 'date_due', 'client', 'agent'] + super().all_the_slots()

    def __lt__(self, other: 'Task') -> bool:
        """Equivalent to inorder? for sorting."""
        if not isinstance(other, Task):
            return NotImplemented

        # Coerce dates or fallback to today()
        date1 = coerce_date(self.date_due) if self.date_due else today()
        date2 = coerce_date(other.date_due) if other.date_due else today()

        # Coerce times or fallback to make_ctime()
        time1 = coerce_ctime(self.time) if self.time else make_ctime()
        time2 = coerce_ctime(other.time) if other.time else make_ctime()

        status1 = self.status
        status2 = other.status

        if date_before(date1, date2):
            return True
        if date_equal(date1, date2):
            if time_before(time1, time2):
                return True
            if time_equal(time1, time2):
                # Compare statuses (assumes status strings can be compared directly)
                return status1 < status2 
        return False

    def print_header(self, *args) -> None:
        """
        Prints the parent header, then appends Task-specific formatting.
        Note: Python's print(end="") handles the stream continuation.
        """
        super().print_header(*args)
        
        d_due = ""
        if self.date_due:
            # Assuming date objects have a print_header or string representation
            d_due = getattr(self.date_due, 'print_header', lambda: str(self.date_due))() or str(self.date_due)
            
        t_due = ""
        if self.time:
            t_due = getattr(self.time, 'print_header', lambda: str(self.time))() or str(self.time)
            
        db_name = f"{self.db.name}: " if self.db and hasattr(self.db, 'name') else ""
        subj = self.subject if self.subject else ""

        print(f" {d_due.ljust(11)}{t_due.ljust(7)}{db_name}{subj}", end="")

    def print_hc(self, args: Any = None) -> None:
        """Hierarchical print, recursively printing child databases."""
        
        # Handle the Lisp argument parsing for indentation
        indent = ""
        if isinstance(args, str):
            indent = args
        elif isinstance(args, list) and len(args) > 0 and isinstance(args[0], str):
            indent = args[0]

        status_char = self.status[0] if self.status else ' '
        if status_char in ['A', 'O']:
            status_char = ' '
        elif status_char == 'P':
            status_char = '/'

        has_db = "db" if self.db else "  "
        
        d_due = ""
        if self.date_due:
            d_due = getattr(self.date_due, 'print_header', lambda: str(self.date_due))() or str(self.date_due)
            
        t_due = ""
        if self.time:
            t_due = getattr(self.time, 'print_header', lambda: str(self.time))() or str(self.time)
            
        db_name = f"{self.db.name}: " if self.db and hasattr(self.db, 'name') else ""
        subj = self.subject if self.subject else ""

        line = f"\n{status_char}   {has_db}       {d_due.ljust(11)}{t_due.ljust(7)}{indent}{db_name}{subj}"
        print(line, end="")

        if self.db and hasattr(self.db, 'all_items'):
            for item in self.db.all_items():
                item.print_hc(indent + "  ")

    def __str__(self) -> str:
        """Equivalent to print-object."""
        # Note: Lisp uses object-hash. id(self) is the Python equivalent.
        return f"#<Task {id(self)} Status: {self.status}>"

    def input_prototype(self, slot: str) -> Callable[[], Any]:
        """Provides initialization prompts, falling back to Record."""
        if slot == 'date_due':
            return lambda: prompted_date_input("Date-due: ")
        return super().input_prototype(slot)

    def update_prototype(self, slot: str) -> Callable[[], Any]:
        """Provides update prompts, falling back to Record."""
        prototypes = {
            'resources': lambda: prompted_string_input("Resources: "),
            'date_due': lambda: prompted_date_input("Date-due: "),
            'time': lambda: prompted_time_input("Time: "),
            'client': lambda: prompted_string_input("Client: "),
            'agent': lambda: prompted_string_input("Agent: ")
        }
        
        if slot in prototypes:
            return prototypes[slot]
        return super().update_prototype(slot)

    @classmethod
    def table_index_fields(cls) -> List[str]:
        return ['agent', 'client'] + super().table_index_fields()


# =====================================================================
# Master Schedule of Tasks Initialization
# =====================================================================

if __name__ == "__main__":
    task_db = make_db()
    
    task_db.name = "task"
    task_db.prompt = "TASK> "
    task_db.struct = Task  # Using 'struct' as the alias for 'class' based on earlier db setup
    
    # Merge Task specific commands with Record commands
    task_commands = {
        'agent': ('agent',),
        'client': ('client',),
        'time': ('time',),
        'date_due': ('date_due', 'due')
    }
    
    # Combine the dictionaries (Python 3.9+)
    task_db.commands = task_commands | RECORD_DB_COMMANDS
    
    init_db(task_db)