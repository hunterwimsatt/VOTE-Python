from pol.analyze import VOTEAnalyzer


def _get_analyzer(manager):
    analyzer = getattr(manager, "analyzer", None)
    if analyzer is None:
        analyzer = VOTEAnalyzer(manager)
        manager.analyzer = analyzer
    return analyzer


def tally_party(manager, party):
    analyzer = _get_analyzer(manager)
    return analyzer.tally_party(party)
