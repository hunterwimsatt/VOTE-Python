from typing import List, Any

from utils import VoteDate, add_days as util_add_days
from utils import current_date as util_current_date

# =====================================================================
# STUBS: External functions and globals
# =====================================================================
def load_dbs(dbs: List[Any]) -> None: pass


def current_date() -> VoteDate:
    return util_current_date()


def add_days(date: Any, days: int) -> VoteDate:
    return util_add_days(date, days)


def date_before(d1: Any, d2: Any) -> bool:
    left = d1 if isinstance(d1, VoteDate) else util_current_date()
    right = d2 if isinstance(d2, VoteDate) else util_current_date()
    return (left.year, left.month, left.day) < (right.year, right.month, right.day)

# Assuming 'task' is a globally available database instance imported from elsewhere
# e.g., from db.dbs.task import task
task = None 

# =====================================================================
# Scheduling Utilities
# =====================================================================

def sched(*args) -> None:
    """
    Prints out items from the task database that are overdue 
    or coming up within the next week (or a given period).
    """
    load_dbs([task])
    
    # Parse the period argument (defaulting to 7 days)
    period = 7
    if args:
        # Handles standard varargs: sched(14)
        if isinstance(args[0], (int, float)):
            period = args[0]
        # Handles the Lisp (caar args) edge case if passed as a nested list: sched([[14]])
        elif isinstance(args[0], list) and args[0] and isinstance(args[0][0], (int, float)):
            period = args[0][0]
            
    a_week = add_days(current_date(), period)
    
    def is_due_soon(item: Any) -> bool:
        # Replicates the ***=>*** binding logic
        if hasattr(item, 'date_due') and item.date_due:
            return date_before(item.date_due, a_week)
        return False

    # Fetch and flatten all tasks from the root database
    all_tasks = get_all_tasks(task.all_items() if task else [])
    
    # Filter tasks using list comprehension
    tasks_due_soon = [item for item in all_tasks if is_due_soon(item)]
    
    # Print the results
    for item in tasks_due_soon:
        if hasattr(item, 'print_header'):
            item.print_header()

def get_all_tasks(items: List[Any]) -> List[Any]:
    """
    Recursively extracts all tasks. If a task contains a child database,
    it extracts the tasks from that child database instead of returning the parent.
    """
    result = []
    
    for item in items:
        # Replicates (db? (task-db (car items)))
        if hasattr(item, 'db') and item.db is not None:
            # Notice: The original Lisp logic skips the parent task and only 
            # returns the children. If you need the parent too, you would add:
            # result.append(item) 
            
            # Recursively fetch items from the child database
            if hasattr(item.db, 'all_items'):
                result.extend(get_all_tasks(item.db.all_items()))
        else:
            result.append(item)
            
    return result