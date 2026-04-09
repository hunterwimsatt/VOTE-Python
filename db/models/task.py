import datetime


class Task:
    """
    Python translation target for lisp task structures.
    Represents generic scheduled work/reminder entries.
    """

    def __init__(self, **kwargs):
        self.symbol = kwargs.get('symbol')
        self.status = kwargs.get('status', 'Active')
        self.index = kwargs.get('index', 0)
        self.current_flag = False

        self.subject = kwargs.get('subject', '')
        self.date_open = self._parse_date(kwargs.get('date_open'))
        self.date_closed = self._parse_date(kwargs.get('date_closed'))
        self.date_due = self._parse_date(kwargs.get('date_due'))
        self.time = kwargs.get('time')

        self.client = kwargs.get('client', '')
        self.agent = kwargs.get('agent', '')
        self.remarks = kwargs.get('remarks', [])
        self.keywords = kwargs.get('keywords', [])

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

    def get_sort_key(self):
        return str(self.date_due or '') + ':' + (self.subject or '')

    def print_header(self):
        stat_char = " " if str(self.status).upper().startswith(('A', 'O')) else str(self.status)[:1]
        current_mark = "*" if self.current_flag else " "
        due = self.date_due.isoformat() if isinstance(self.date_due, datetime.date) else str(self.date_due or '')
        return f"{stat_char}{current_mark} {self.index:<4} {due:<12} {self.subject}"

    def __repr__(self):
        return f"<Task {self.symbol} '{self.subject}'>"

    def __str__(self):
        return self.print_header()

    @classmethod
    def table_index_fields(cls):
        return ['symbol', 'subject', 'date_due', 'client', 'agent', 'keywords']
