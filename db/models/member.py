import datetime


class Member:
    """
    Python translation target for lisp/pol/member.lisp.
    Represents a congressional member and their voting/stance history.
    """

    def __init__(self, **kwargs):
        self.symbol = kwargs.get('symbol')
        self.status = kwargs.get('status', 'Active')
        self.index = kwargs.get('index', 0)
        self.current_flag = False
        self.date_open = self._parse_date(kwargs.get('date_open'))
        self.date_closed = self._parse_date(kwargs.get('date_closed'))

        self.name = kwargs.get('name', '')
        self.english_short = kwargs.get('english_short', '')
        self.gender = kwargs.get('gender', '')
        self.party = kwargs.get('party', '')
        self.district = kwargs.get('district', '')
        self.term_start = kwargs.get('term_start', '')
        self.term_end = kwargs.get('term_end', '')

        self.keywords = kwargs.get('keywords', [])
        self.committees = kwargs.get('committees', [])

        self.credo = kwargs.get('credo', [])
        self.stances = kwargs.get('stances', [])
        self.relations = kwargs.get('relations', [])
        self.pro_rel_stances = kwargs.get('pro_rel_stances', [])
        self.con_rel_stances = kwargs.get('con_rel_stances', [])
        self.votes = kwargs.get('votes', [])
        self.new_votes = kwargs.get('new_votes', [])

        self.notes = kwargs.get('notes', [])
        self.remarks = kwargs.get('remarks', [])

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
        return self.name or self.symbol or ''

    def print_header(self):
        stat_char = " "
        if self.status:
            first_char = self.status[0].upper()
            if first_char in ['A', 'O']:
                stat_char = " "
            elif first_char == 'P':
                stat_char = "/"
            else:
                stat_char = first_char

        current_mark = "*" if self.current_flag else " "
        return f"{stat_char}{current_mark} {self.index:<4} {self.name:<28} {self.party:<3} {self.district}"

    def pretty_print(self):
        print(self.print_header())
        if self.committees:
            print(f"  Committees: {self.committees}")
        if self.credo:
            print(f"  Credo: {self.credo}")
        if self.stances:
            print(f"  Stances: {self.stances}")
        if self.relations:
            print(f"  Relations: {self.relations}")
        if self.votes:
            print(f"  Votes ({len(self.votes)}): {self.votes[:10]}")

    def __repr__(self):
        return f"<Member {self.symbol} '{self.name}'>"

    def __str__(self):
        return self.print_header()

    @classmethod
    def table_index_fields(cls):
        return [
            'symbol',
            'name',
            'party',
            'district',
            'keywords',
            'committees',
            'stances',
            'credo',
            'votes'
        ]
