from dataclasses import dataclass
from typing import Optional

from gen.nouns import gen_np
from gen.verbs import gen_verb


@dataclass
class VP:
    verb: str
    object: Optional[object] = None
    passive: bool = False
    tense: str = "present"
    gerund: bool = False

    def render(self, subject=None):
        v = gen_verb(subject, self.verb, passive=self.passive, tense=self.tense, gerund=self.gerund)
        if self.object is None:
            return v
        return f"{v} {gen_np(self.object, case='ACC')}"


def prompted_defined_symbol_input(prompt, choices):
    raise RuntimeError(
        "Interactive prompting is not available in non-REPL generation mode. "
        f"Prompt requested: {prompt}; valid choices: {choices}"
    )
