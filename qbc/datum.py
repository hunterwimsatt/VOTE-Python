from qbc.models import Datum


def init_datum(args):
    issue, value, source, source_db = args
    return Datum(issue=issue, value=value, source=source, source_db=source_db)


__all__ = ["init_datum", "Datum"]
