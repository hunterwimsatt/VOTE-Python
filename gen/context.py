from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class GenerationContext:
    audience: Any = None
    decision: Any = None
    subject: Any = None
    reasons: List[Any] = field(default_factory=list)
    downside: List[Any] = field(default_factory=list)
    style: str = "neutral"
    flags: Dict[str, Any] = field(default_factory=dict)


def init_context():
    return GenerationContext()
