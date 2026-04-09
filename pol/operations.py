from db.data_loaders import initialize_system
from pol.cg import VOTESimulator
from pol.generation import generate_decision_explanation
from pol.analyze import VOTEAnalyzer
from gen.load_gen import init_gen
from qbc import init_qbc


def init_operations(data_directory=None):
    manager = initialize_system(data_directory)
    manager.gen = init_gen()
    manager.qbc = init_qbc()
    manager.generate_decision_explanation = generate_decision_explanation
    manager.simulator = VOTESimulator(manager)
    manager.analyzer = VOTEAnalyzer(manager)
    return manager


def vote(manager, member_id, bill_id, verbose=True):
    if not hasattr(manager, "simulator"):
        manager.simulator = VOTESimulator(manager)
    return manager.simulator.vote(member_id, bill_id, verbose=verbose)


def vote_all(manager, target_id=None, verbose=False):
    if not hasattr(manager, "simulator"):
        manager.simulator = VOTESimulator(manager)
    return manager.simulator.vote_all(target_id=target_id, verbose=verbose)


def analyze_all(manager):
    if not hasattr(manager, "analyzer"):
        manager.analyzer = VOTEAnalyzer(manager)
    manager.analyzer.tally_scores()
    manager.analyzer.tally_da_scores()
    manager.analyzer.analyze_scores()
