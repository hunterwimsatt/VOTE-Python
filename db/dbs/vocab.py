from typing import Any, List, Optional, Callable
from db.dbs.record import Record, RECORD_DB_COMMANDS
from utils import current_date as util_current_date

# =====================================================================
# STUBS: External functions and utilities
# =====================================================================
def generate_symbol(prefix: str) -> str: pass
def prompted_string_input(prompt: str) -> str: pass
def prompted_string_list_input(prompt: str) -> List[str]: pass
def prompted_list_input(prompt: str) -> List[str]: pass
def prompted_date_input(prompt: str) -> Any: pass
def make_db() -> Any: pass
def init_db(db_instance: Any) -> None: pass


def current_date() -> Any:
    return util_current_date()


def capitalize(s: str) -> str:
    return s.capitalize() if isinstance(s, str) else str(s).capitalize()

# =====================================================================
# Vocab Class
# =====================================================================

class Vocab(Record):
    """Vocab Class - inherits from Record"""

    def __init__(self):
        super().__init__()
        # Fields specific to Vocab (base Record fields are inherited)
        self.word: Optional[str] = None          # text header (string)
        self.source: Optional[str] = None        # text (string)
        self.definition: List[str] = []          # text (list of strings)

    @classmethod
    def all_the_slots(cls) -> List[str]:
        """Combines Vocab slots with Record slots."""
        # Note: Lisp 'vocab' doesn't explicitly use Record's 'subject' and 'remarks',
        # but they are safely inherited and left empty. 'word' acts as 'subject'.
        return ['word', 'source', 'definition'] + super().all_the_slots()

    def __lt__(self, other: 'Vocab') -> bool:
        """Equivalent to inorder? Lisp method."""
        if not isinstance(other, Vocab):
            return NotImplemented
            
        word1 = self.word or ""
        word2 = other.word or ""
        
        # Simple alphabetical sort by word
        return word1 < word2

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
        db_name = f"{self.db.name}: " if self.db and hasattr(self.db, 'name') else ""
        word = self.word if self.word else ""

        print(f"\n{status_char} {flag}{has_db} {idx.ljust(8)}{db_name}{word}", end="")

    def print_hc(self, args: Any = None) -> None:
        """Hierarchical print, recursively printing child databases."""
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
        db_name = f"{self.db.name}: " if self.db and hasattr(self.db, 'name') else ""
        word = self.word if self.word else ""

        line = f"\n{status_char}   {has_db} {indent}{db_name}{word}"
        print(line, end="")

        if self.db and hasattr(self.db, 'all_items'):
            for item in self.db.all_items():
                item.print_hc(indent + "  ")

    def __str__(self) -> str:
        """Equivalent to the 'print' handler."""
        return f"#<Vocab {id(self)} Word: {self.word}>"

    def input_prototype(self, slot: str) -> Callable[[], Any]:
        """Provides initialization prompts, falling back to Record."""
        if slot == 'word':
            return lambda: prompted_string_input("Word: ")
        
        # Override the default Record symbol generation to use 'vocab' instead of class name
        if slot == 'symbol':
            return lambda: generate_symbol('vocab')
            
        return super().input_prototype(slot)

    def update_prototype(self, slot: str) -> Callable[[], Any]:
        """Provides update prompts, falling back to Record."""
        prototypes = {
            'word': lambda: prompted_string_input("Word: "),
            'definition': lambda: prompted_string_list_input("Definition: "),
            'source': lambda: prompted_string_input("Source: ")
        }
        
        if slot in prototypes:
            return prototypes[slot]
        return super().update_prototype(slot)

    @classmethod
    def table_index_fields(cls) -> List[str]:
        return ['keywords', 'word', 'source']


# =====================================================================
# Master Database for Vocab Initialization
# =====================================================================

if __name__ == "__main__":
    vocab_db = make_db()
    
    vocab_db.data_file = "~/t/db/data/vocab"
    vocab_db.name = "vocab"
    vocab_db.prompt = "VOCAB> "
    vocab_db.struct = Vocab 
    vocab_db.print_file = "~/t/db/data/vocab.print"
    
    # Merge Vocab specific commands with Record commands
    vocab_commands = {
        'source': ('source',),
        'definition': ('definition', 'define', 'def'),
        'word': ('word',)
    }
    
    # Combine the dictionaries (Python 3.9+)
    vocab_db.commands = vocab_commands | RECORD_DB_COMMANDS
    
    init_db(vocab_db)