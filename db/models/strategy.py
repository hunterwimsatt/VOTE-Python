import datetime


class Strategy:
    """
    Python translation target for lisp/pol/strategy.lisp.
    Represents a strategy rule + preamble/protocol metadata.
    """

    def __init__(self, **kwargs):
        self.symbol = kwargs.get('symbol')
        self.status = kwargs.get('status', 'Active')
        self.index = kwargs.get('index', 0)
        self.current_flag = False
        self.date_open = self._parse_date(kwargs.get('date_open'))
        self.date_closed = self._parse_date(kwargs.get('date_closed'))

        self.name = kwargs.get('name', '')
        self.sort_key = kwargs.get('sort_key')
        self.synonyms_list = kwargs.get('synonyms', [])
        self.rank = kwargs.get('rank', 'C')

        self.test = kwargs.get('test', [])
        self.test_code = kwargs.get('test_code', '')
        self.preamble = kwargs.get('preamble', '')
        self.protocol = kwargs.get('protocol', '')
        self.quotes = kwargs.get('quotes', [])
        self.example = kwargs.get('example', [])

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
        if self.sort_key:
            return self.sort_key
        if self.rank:
            return self.rank
        return self.name or self.symbol or ''

    def print_header(self):
        stat_char = " " if str(self.status).upper().startswith(('A', 'O')) else str(self.status)[:1]
        current_mark = "*" if self.current_flag else " "
        return f"{stat_char}{current_mark} {self.index:<4} [{self.rank}] {self.name:<32} {self.test_code}"

    def pretty_print(self):
        print(self.print_header())
        if self.test:
            print(f"  Test: {self.test}")
        if self.protocol:
            print(f"  Protocol: {self.protocol}")
        if self.preamble:
            print(f"  Preamble: {self.preamble}")

    def __repr__(self):
        return f"<Strategy {self.symbol} '{self.name}'>"

    def __str__(self):
        return self.print_header()

    @classmethod
    def table_index_fields(cls):
        return ['symbol', 'name', 'synonyms_list', 'rank', 'test_code', 'protocol', 'preamble']
