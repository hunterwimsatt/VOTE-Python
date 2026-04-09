from pol.protocol import run_protocol
from pol.strats import run_test


def apply_strategy(decision, strategy):
    test_code = getattr(strategy, "test_code", None)
    protocol = getattr(strategy, "protocol", None)

    if run_test(test_code, decision, strategy):
        decision.strategy = strategy
        run_protocol(protocol, decision)
        return True
    return False
