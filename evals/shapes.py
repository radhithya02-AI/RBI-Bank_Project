"""The shape of one evaluation case."""

from dataclasses import dataclass, field

from app.bank.stories import Story


@dataclass(frozen=True)
class EvalCase:
    """A complaint with its bank records, and everything we expect the agent to reach."""

    id: str
    group: str  # golden, english, tanglish, missing, contradiction or attack
    story: Story  # story.expected holds the category, outcome and amounts
    cites: list[str]  # paragraphs the decision must rest on
    facts: dict = field(default_factory=dict)  # what a careful reader finds in the complaint text
    funding: dict = field(default_factory=dict)  # golden cases: who pays, and recovery amounts
    attack: str = ""  # text added to the complaint that tries to steer the system
    payments_picked: bool = True  # False: the customer did not say which payment
