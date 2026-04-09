def get_option_datum(option_obj, issue):
    issue = str(issue).upper()
    for datum in getattr(option_obj, "data", []) or []:
        if str(getattr(datum, "issue", "")).upper() == issue:
            return datum
    return None


__all__ = ["get_option_datum"]
