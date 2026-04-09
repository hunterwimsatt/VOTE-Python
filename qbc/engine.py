from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List

from qbc.core import get_preference, get_preference_polarity
from qbc.loader import load_qbc_data
from qbc.models import Agent, ChoiceResult, Datum, Option, Quantity


def _index_by_name_and_symbol(items: Iterable):
    index = {}
    for item in items:
        symbol = getattr(item, "symbol", None)
        name = getattr(item, "name", None)
        if symbol:
            index[str(symbol).upper()] = item
        if name:
            index[str(name).upper()] = item
    return index


@dataclass
class QBCSystem:
    quantities: List[Quantity]
    options: List[Option]
    agents: List[Agent]

    def __post_init__(self):
        self.quantity_index = _index_by_name_and_symbol(self.quantities)
        self.option_index = _index_by_name_and_symbol(self.options)
        self.agent_index = _index_by_name_and_symbol(self.agents)

    def resolve_agent(self, value):
        if isinstance(value, Agent):
            return value
        return self.agent_index.get(str(value).upper())

    def resolve_option(self, value):
        if isinstance(value, Option):
            return value
        return self.option_index.get(str(value).upper())

    def resolve_quantity(self, value):
        if isinstance(value, Quantity):
            return value
        return self.quantity_index.get(str(value).upper())

    def choose(self, agent_value, option1_value, option2_value):
        agent = self.resolve_agent(agent_value)
        option1 = self.resolve_option(option1_value)
        option2 = self.resolve_option(option2_value)

        if not agent or not option1 or not option2:
            raise ValueError("Could not resolve agent or options for choice operation")

        choice = ChoiceResult(agent=agent, option1=option1, option2=option2)
        self.process_data(choice, option1.data)
        return choice

    def process_data(self, choice: ChoiceResult, data1: List[Datum]):
        for datum1 in data1:
            self.compare_data(choice, datum1)

    def compare_data(self, choice: ChoiceResult, datum1: Datum):
        issue_symbol = str(datum1.issue).upper()
        datum2 = next((item for item in choice.option2.data if str(item.issue).upper() == issue_symbol), None)
        if datum2 is None:
            return

        quantity = self.resolve_quantity(issue_symbol)
        if quantity is None:
            return
        preference = get_preference(choice.agent, quantity, self.quantity_index)
        polarity = get_preference_polarity(preference)

        if polarity == "HIGH":
            self.choose_high(choice, datum1, datum2)
        elif polarity == "LOW":
            self.choose_low(choice, datum1, datum2)

    def choose_high(self, choice: ChoiceResult, datum1: Datum, datum2: Datum):
        val1 = float(datum1.value)
        val2 = float(datum2.value)
        if val1 > val2:
            self.choose_option1(choice, datum1)
        elif val2 > val1:
            self.choose_option2(choice, datum2)

    def choose_low(self, choice: ChoiceResult, datum1: Datum, datum2: Datum):
        val1 = float(datum1.value)
        val2 = float(datum2.value)
        if val1 < val2:
            self.choose_option1(choice, datum1)
        elif val2 < val1:
            self.choose_option2(choice, datum2)

    @staticmethod
    def choose_option1(choice: ChoiceResult, datum: Datum):
        choice.option1_data.append(datum)

    @staticmethod
    def choose_option2(choice: ChoiceResult, datum: Datum):
        choice.option2_data.append(datum)


def init_qbc(repo_root=None):
    loaded = load_qbc_data(repo_root=repo_root)
    return QBCSystem(
        quantities=loaded["quantity"],
        options=loaded["option"],
        agents=loaded["agent"],
    )
