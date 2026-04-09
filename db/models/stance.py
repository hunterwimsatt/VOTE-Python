class Stance:
    """
    Python translation target for lisp/pol/stance.lisp.
    Lightweight stance tuple wrapper: [issue, side, importance, source, source_db].
    """

    def __init__(self, issue=None, side=None, importance='C', source=None, source_db=None, **kwargs):
        self.issue = issue
        self.side = str(side).upper() if side else side
        self.importance = str(importance).upper() if importance else 'C'
        self.source = source
        self.source_db = str(source_db).upper() if source_db else source_db

        for key, value in kwargs.items():
            if not hasattr(self, key):
                setattr(self, key, value)

    @classmethod
    def from_any(cls, value):
        if isinstance(value, cls):
            return value
        if isinstance(value, (list, tuple)):
            data = list(value) + [None] * (5 - len(value))
            return cls(data[0], data[1], data[2], data[3], data[4])
        if isinstance(value, dict):
            return cls(**value)
        return cls(issue=value)

    def as_list(self):
        return [self.issue, self.side, self.importance, self.source, self.source_db]

    def __repr__(self):
        return f"<Stance {self.issue} {self.side} {self.importance}>"
