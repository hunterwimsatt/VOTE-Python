import datetime

class Bill:
    """
    Python translation of (defclass bill).
    Represents a specific piece of legislation.
    """
    def __init__(self, **kwargs):
        # Base Record fields (inferred from usage and generic logic)
        self.symbol = kwargs.get('symbol')
        self.status = kwargs.get('status', 'Active')
        self.index = kwargs.get('index', 0)
        self.current_flag = False
        
        # Core Bill fields
        self.name = kwargs.get('name', '')
        self.english = kwargs.get('english', '')
        self.french = kwargs.get('french', '')
        self.bnumber = kwargs.get('bnumber', '')
        self.sort_key = kwargs.get('sort_key', '')
        self.synonyms_list = kwargs.get('synonyms', [])
        self.date_of_vote = self._parse_date(kwargs.get('date_of_vote'))
        self.vote_tally = kwargs.get('vote_tally', [])
        self.pres_pos = kwargs.get('pres_pos', '')
        self.test_bill = kwargs.get('test_bill', False)
        self.session = kwargs.get('session', '')
        
        # Relationships and Categorization
        self.isa = kwargs.get('isa', [])
        self.isa_depth = kwargs.get('isa_depth', '')
        self.instances = kwargs.get('instances', [])
        self.majority_factor = kwargs.get('majority_factor', 1)
        self.issues = kwargs.get('issues', [])
        self.importance = kwargs.get('importance', 'C')
        
        # Implications of voting
        self.stance_for = kwargs.get('stance_for', [])
        self.stance_agn = kwargs.get('stance_agn', [])
        self.i_stance_for = kwargs.get('i_stance_for', [])
        self.i_stance_agn = kwargs.get('i_stance_agn', [])
        
        # Miscellaneous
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
        return date_val

    # --- Properties and Computed Fields ---

    @property
    def id(self):
        """Corresponds to (defmethod id)."""
        return self.symbol

    def get_english(self):
        """Corresponds to (defmethod english)."""
        # Simplification: original Lisp checked a global *english* flag
        if self.english:
            return self.english
        elif self.french:
            return self.french # Placeholder if french logic was needed
        else:
            return f"the {self.name}"

    def get_english_short(self):
        """Corresponds to (defmethod english-short)."""
        return self.bnumber

    def get_synonyms(self):
        """
        Returns all valid identifiers for the bill.
        Corresponds to (defmethod synonyms).
        """
        names = []
        if self.name and " " not in self.name:
            names.append(self.name)
        names.extend(self.synonyms_list)
        return names

    def get_sort_key(self):
        """Corresponds to (defmethod sort-key)."""
        return self.sort_key if self.sort_key else self.name

    # --- Display Methods ---

    def print_header(self):
        """
        Generates a concise 1-line summary string.
        Corresponds to (defmethod print-header).
        """
        # Determine status char
        stat_char = " "
        if self.status:
            first_char = self.status[0].upper()
            if first_char in ['A', 'O']: stat_char = " "
            elif first_char == 'P': stat_char = "/"
            else: stat_char = first_char
            
        current_mark = "*" if self.current_flag else " "
        
        # Format string
        header = (f"{stat_char}{current_mark} {self.index:<4} "
                  f"{self.isa_depth}{self.bnumber} {self.session} "
                  f"[{self.importance}]{'*' if self.test_bill else ' '} {self.name}")
        return header

    def pretty_print(self):
        """
        Detailed printout of the bill's attributes.
        Corresponds to (defmethod print-hc) and (defmethod pretty-print).
        """
        print(f"\n{self.bnumber}: [{self.importance}]               {self.name}")
        
        date_str = self.date_of_vote.strftime("%m/%d/%Y") if isinstance(self.date_of_vote, datetime.date) else "-none-"
        print(f"  Session: {self.session}, Date: {date_str}")
        print(f"  Vote tally: {self.vote_tally}")
        
        # Print Stances
        st_map = [
            ("Stance-FOR:", self.stance_for),
            ("Stance-AGN:", self.stance_agn),
            ("I-Stance-FOR:", self.i_stance_for),
            ("I-Stance-AGN:", self.i_stance_agn)
        ]
        for label, stances in st_map:
            if stances:
                print(f"\n{label:<25}")
                for st in stances:
                    print(f"    {st}")

        # Print Notes/Remarks
        if self.notes:
            print("\nNotes:               ********")
            for note in self.notes:
                print(f"    {note}")
        print("")

    def __repr__(self):
        return f"<Bill {self.symbol} '{self.name}'>"

    def __str__(self):
        return self.print_header()

    # --- Configs required by the Manager ---

    @classmethod
    def table_index_fields(cls):
        """Fields that the Database engine should hash for quick lookups."""
        return ['synonyms_list', 'symbol', 'bnumber', 'isa', 'issues']