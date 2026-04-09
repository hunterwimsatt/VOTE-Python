import datetime


class Issue:
    """
    Python translation target for lisp/pol/issue.lisp.
    Represents a political issue with supporting/opposing stance implications.
    """

    def __init__(self, **kwargs):
        self.symbol = kwargs.get('symbol')
        self.status = kwargs.get('status', 'Active')
        self.index = kwargs.get('index', 0)
        self.current_flag = False
        self.date_open = self._parse_date(kwargs.get('date_open'))
        self.date_closed = self._parse_date(kwargs.get('date_closed'))

        self.name = kwargs.get('name', '')
        self.type = kwargs.get('type', '')
        self.polarity = kwargs.get('polarity', '')

        self.english = kwargs.get('english', '')
        self.english_short = kwargs.get('english_short', '')
        self.pro_english = kwargs.get('pro_english', '')
        self.con_english = kwargs.get('con_english', '')

        self.synonyms_list = kwargs.get('synonyms', [])
        self.keywords = kwargs.get('keywords', [])

        self.isa = kwargs.get('isa', [])
        self.isa_depth = kwargs.get('isa_depth', '')
        self.instances = kwargs.get('instances', [])

        self.groups = kwargs.get('groups', [])
        self.pro_stances = kwargs.get('pro_stances', [])
        self.con_stances = kwargs.get('con_stances', [])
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
        return f"{stat_char}{current_mark} {self.index:<4} {self.name:<35} P:{len(self.pro_stances):>2} C:{len(self.con_stances):>2}"

    def pretty_print(self):
        print(self.print_header())
        if self.polarity:
            print(f"  Polarity: {self.polarity}")
        if self.isa:
            print(f"  ISA: {self.isa}")
        if self.pro_stances:
            print(f"  Pro stances: {self.pro_stances}")
        if self.con_stances:
            print(f"  Con stances: {self.con_stances}")
        if self.norm:
            print(f"  Norm: {self.norm}")

    def __repr__(self):
        return f"<Issue {self.symbol} '{self.name}'>"

    def __str__(self):
        return self.print_header()

    @classmethod
    def table_index_fields(cls):
        return ['symbol', 'name', 'synonyms_list', 'isa', 'groups', 'keywords', 'pro_stances', 'con_stances']
