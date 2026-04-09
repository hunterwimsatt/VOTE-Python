import datetime

class District:
    """
    Python translation of the (define-structure-type district).
    Represents a congressional or voting district.
    """
    def __init__(self, **kwargs):
        # --- Base Record Fields ---
        self.symbol = kwargs.get('symbol')
        self.status = kwargs.get('status', 'Active')
        self.index = kwargs.get('index', 0)
        self.current_flag = False
        self.date_open = self._parse_date(kwargs.get('date_open'))
        self.date_closed = self._parse_date(kwargs.get('date_closed'))
        
        # --- District Specific Fields ---
        self.state = kwargs.get('state', '')
        self.number = str(kwargs.get('number', ''))
        
        # Auto-generate name if not provided (e.g., "CT-3")
        self.name = kwargs.get('name')
        if not self.name and self.state and self.number:
            self.name = f"{self.state}-{self.number}"
            
        # If no symbol is provided, derive it from the name
        if not self.symbol and self.name:
            self.symbol = self.name.replace(" ", "_").upper()
            
        self.sort_key = kwargs.get('sort_key', self.name)
        self.keywords = kwargs.get('keywords', [])
        self.synonyms_list = kwargs.get('synonyms', [])
        
        self.incumbent = kwargs.get('incumbent', '')
        self.party = kwargs.get('party', '')
        
        # --- Relational Fields ---
        self.instances = kwargs.get('instances', [])
        self.isa = kwargs.get('isa', [])
        self.isa_depth = kwargs.get('isa_depth', '')
        self.groups = kwargs.get('groups', [])
        self.issues = kwargs.get('issues', [])
        
        # --- Text Fields ---
        self.remarks = kwargs.get('remarks', [])
        self.notes = kwargs.get('notes', [])

        # Catch any additional unstructured kwargs
        for k, v in kwargs.items():
            if not hasattr(self, k):
                setattr(self, k, v)

    def _parse_date(self, date_val):
        """Helper to convert JSON [M, D, Y] format to a Python date."""
        if isinstance(date_val, list) and len(date_val) >= 3:
            try:
                return datetime.date(date_val[2], date_val[0], date_val[1])
            except ValueError:
                return None
        elif not date_val:
            return datetime.date.today()
        return date_val

    @property
    def id(self):
        """Corresponds to (defmethod id)."""
        return self.symbol

    def get_synonyms(self):
        """
        Returns all valid identifiers.
        Corresponds to (defmethod synonyms).
        """
        names = []
        if self.name and " " not in self.name:
            names.append(self.name)
        names.extend(self.synonyms_list)
        return names

    # --- Display Methods ---

    def print_header(self):
        """
        Generates a concise 1-line summary string.
        Corresponds to (defmethod print-header).
        """
        stat_char = " "
        if self.status:
            first_char = self.status[0].upper()
            if first_char in ['A', 'O']: stat_char = " "
            elif first_char == 'P': stat_char = "/"
            else: stat_char = first_char
            
        current_mark = "*" if self.current_flag else " "
        
        # Output format matching Lisp: status, flag, index, name, party, incumbent
        return (f"{stat_char}{current_mark} {self.index:<4} "
                f"{self.isa_depth}{self.name:<10} {self.party:<2}: {self.incumbent}")

    def pretty_print(self):
        """
        Detailed printout of the district's attributes.
        Corresponds to (defmethod print-hc) and (defmethod pretty-print).
        """
        print(f"\n{self.isa_depth}{self.name:<10} {self.party:<2} {self.incumbent}")
        
        lists_to_print = [
            ("Names:", self.get_synonyms()),
            ("ISA:", self.isa),
            ("Groups:", self.groups),
            ("Issues:", self.issues),
            ("Keywords:", self.keywords)
        ]
        
        for label, items in lists_to_print:
            if items:
                print(f"  {label:<10} {items}")

        if self.remarks:
            print("\nRemarks:")
            for remark in self.remarks:
                print(f"    {remark}")

        if self.notes:
            print("\nNotes:        ********")
            for note in self.notes:
                print(f"    {note}")
        print("")

    def __repr__(self):
        return f"<District {self.symbol} '{self.name}'>"

    def __str__(self):
        return self.print_header()

    # --- Configs required by the Manager ---

    @classmethod
    def table_index_fields(cls):
        """
        Fields that the Database engine should hash for quick lookups.
        Corresponds to (defmethod table-index-fields).
        """
        return ['synonyms_list', 'symbol', 'isa', 'keywords', 'issues', 'groups']