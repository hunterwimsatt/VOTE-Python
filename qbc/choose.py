from qbc.engine import QBCSystem


def choose(system: QBCSystem, agent, option1, option2):
    return system.choose(agent, option1, option2)


__all__ = ["choose"]
