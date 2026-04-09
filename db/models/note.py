import datetime

class Note:
    """
    Python translation of (defclass note).
    Represents a simple text note with a date, subject, and remarks.
    """
    def __init__(self, symbol=None, date_open=None, subject=None, remarks=None, **kwargs):
        self.symbol = symbol
        # Handle both [M, D, Y] lists from JSON and native datetime objects
        self.date_open = self._parse_date(date_open) if date_open else datetime.date.today()
        self.subject = subject or ""
        self.remarks = remarks or []
        
        # Catch any extra attributes passed from JSON
        for key, value in kwargs.items():
            setattr(self, key, value)

    def _parse_date(self, date_val):
        """Helper to convert JSON [M, D, Y] format to a Python date."""
        if isinstance(date_val, list) and len(date_val) >= 3:
            try:
                return datetime.date(date_val[2], date_val[0], date_val[1])
            except ValueError:
                return None
        return date_val

    @property
    def id(self):
        """Corresponds to (defmethod id ((self note)))."""
        return self.symbol

    def print_header(self):
        """
        Returns a single-line summary string.
        Corresponds to (defmethod print-header).
        """
        date_str = self.date_open.strftime("%m/%d/%Y") if isinstance(self.date_open, datetime.date) else str(self.date_open)
        return f"{date_str:<15} {self.subject}"

    def pretty_print(self):
        """
        Prints the full, formatted details of the note.
        Corresponds to (defmethod pretty-print).
        """
        if self.subject:
            print(f"Subject:        {self.subject}")
        
        if self.remarks:
            print("Remarks:")
            for remark in self.remarks:
                print(f"                {remark}")

    def __repr__(self):
        """Corresponds to (defmethod print-object)."""
        return f"<Note {self.symbol}>"

    def __str__(self):
        return self.print_header()

    @classmethod
    def input_prompts(cls):
        """
        Defines the prompts and default behaviors for creating a new Note interactively.
        Corresponds to (defmethod input-prototype).
        """
        return {
            "symbol": "GENERATED_BY_MANAGER", # The manager's add_command handles this via Gensym
            "date_open": datetime.date.today(),
            "subject": "Subject: ",
            "remarks": "Remarks (enter multiple lines, blank line to finish): "
        }