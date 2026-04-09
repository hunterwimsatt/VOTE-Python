from qbc.models import ChoiceResult


def choice_result(choice: ChoiceResult):
    winner = choice.winner
    if winner is None:
        return "TIE"
    return winner.name


def choice_summary(choice: ChoiceResult):
    winner = choice_result(choice)
    return {
        "agent": choice.agent.name,
        "option1": choice.option1.name,
        "option2": choice.option2.name,
        "winner": winner,
        "score": choice.score,
        "option1_reasons": len(choice.option1_data),
        "option2_reasons": len(choice.option2_data),
    }


__all__ = ["choice_result", "choice_summary", "ChoiceResult"]
