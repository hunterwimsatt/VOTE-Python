import datetime


class Group:
    """
    Python translation target for lisp/pol/group.lisp.
    Represents a constituency/group or lobby entity.
    """

    def __init__(self, **kwargs):
        self.symbol = kwargs.get('symbol')
        self.status = kwargs.get('status', 'Active')
        self.index = kwargs.get('index', 0)
        self.current_flag = False
        self.date_open = self._parse_date(kwargs.get('date_open'))
        self.date_closed = self._parse_date(kwargs.get('date_closed'))

        self.name = kwargs.get('name', '')
        self.english = kwargs.get('english', '')
        self.english_short = kwargs.get('english_short', '')
        self.pro_english = kwargs.get('pro_english', '')
        self.con_english = kwargs.get('con_english', '')

        self.synonyms_list = kwargs.get('synonyms', [])
        self.keywords = kwargs.get('keywords', [])
        self.number = kwargs.get('number', '')

        self.isa = kwargs.get('isa', [])
        self.isa_depth = kwargs.get('isa_depth', '')
        self.instances = kwargs.get('instances', [])

        self.issues = kwargs.get('issues', [])
        self.stances = kwargs.get('stances', [])
        self.norm = kwargs.get('norm')

        self.remarks = kwargs.get('remarks', [])
        self.notes = kwargs.get('notes', [])

        for key, value in kwargs.items():
            if not hasattr(self, key):
                setattr(self, key, value)

    def _parse_date(self, date_val):
        if isinstance(date_val, list) and len(date_val) >= 3:
            try:
                return datetime.date(date_val[2], date_val[0], date_val[1])
            except ValueError:
                return None
        return date_val

    @property
    def id(self):
        return self.symbol

    def get_synonyms(self):
        names = []
        if self.name and " " not in self.name:
            names.append(self.name)
        names.extend(self.synonyms_list)
        return names

    def get_sort_key(self):
        return self.name or self.symbol or ''

    def print_header(self):
        stat_char = " " if str(self.status).upper().startswith(('A', 'O')) else str(self.status)[:1]
        current_mark = "*" if self.current_flag else " "
        return f"{stat_char}{current_mark} {self.index:<4} {self.name:<30} {len(self.stances):>3} stances"

    def pretty_print(self):
        print(self.print_header())
        if self.isa:
            print(f"  ISA: {self.isa}")
        if self.issues:
            print(f"  Issues: {self.issues}")
        if self.stances:
            print(f"  Stances: {self.stances}")
        if self.norm:
            print(f"  Norm: {self.norm}")

    def __repr__(self):
        return f"<Group {self.symbol} '{self.name}'>"

    def __str__(self):
        return self.print_header()

    @classmethod
    def table_index_fields(cls):
        return ['symbol', 'name', 'synonyms_list', 'isa', 'issues', 'keywords']
