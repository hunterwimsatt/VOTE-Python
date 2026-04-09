from pol.analyze import VOTEAnalyzer


def _get_analyzer(manager):
    analyzer = getattr(manager, "analyzer", None)
    if analyzer is None:
        analyzer = VOTEAnalyzer(manager)
        manager.analyzer = analyzer
    return analyzer


def analyze_scores(manager, deep_only=False):
    analyzer = _get_analyzer(manager)
    return analyzer.analyze_scores(deep_only=deep_only)


def print_score_results(manager):
    analyzer = _get_analyzer(manager)
    return analyzer.print_score_results()
