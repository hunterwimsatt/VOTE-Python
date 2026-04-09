from db.data_loaders import initialize_system
from pol.cg import VOTESimulator
from pol.generation import generate_decision_explanation
from pol.analyze import VOTEAnalyzer
from gen.load_gen import init_gen
from qbc import init_qbc


def init_pol(data_directory=None):
    manager = initialize_system(data_directory)
    manager.gen = init_gen()
    manager.qbc = init_qbc()
    manager.generate_decision_explanation = generate_decision_explanation
    manager.simulator = VOTESimulator(manager)
    manager.analyzer = VOTEAnalyzer(manager)
    return manager


def newload_dbs(manager, db_names):
    loaded = []
    for db_name in db_names:
        db = manager.databases.get(str(db_name).upper())
        if db:
            loaded.append(db)
    return loaded
