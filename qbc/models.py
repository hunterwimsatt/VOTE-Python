from dataclasses import dataclass, field
from typing import Any, List, Optional


@dataclass
class Preference:
    issue: str
    polarity: str
    importance: str
    source: str
    source_db: str


@dataclass
class Datum:
    issue: str
    value: Any
    source: str
    source_db: str


@dataclass
class Quantity:
    symbol: str
    name: str
    importance: Optional[str] = None
    norm: Optional[str] = None
    synonyms: List[str] = field(default_factory=list)
    dimension: List[str] = field(default_factory=list)
    formula: List[Any] = field(default_factory=list)
    status: str = "Active"
    date_open: Optional[List[int]] = None


@dataclass
class Option:
    symbol: str
    name: str
    importance: Optional[str] = None
    data: List[Datum] = field(default_factory=list)
    status: str = "Active"
    date_open: Optional[List[int]] = None


@dataclass
class Agent:
    symbol: str
    name: str
    importance: Optional[str] = None
    english: Optional[str] = None
    preferences: List[Preference] = field(default_factory=list)
    status: str = "Active"
    date_open: Optional[List[int]] = None


@dataclass
class ChoiceResult:
    agent: Agent
    option1: Option
    option2: Option
    option1_data: List[Datum] = field(default_factory=list)
    option2_data: List[Datum] = field(default_factory=list)

    @property
    def score(self):
        return len(self.option1_data) - len(self.option2_data)

    @property
    def winner(self):
        if self.score > 0:
            return self.option1
        if self.score < 0:
            return self.option2
        return None

