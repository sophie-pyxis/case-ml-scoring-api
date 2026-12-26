"""The things that can go wrong, each with its own name.

What it does: gives every expected failure a class, so no caller has to read a message.
Who calls it: model.py and service.py raise them; http_rules.py turns them into status codes.
What it returns: nothing; these are exceptions.

    rule broken -> named error -> http_rules.STATUS -> 400, 404, 409 or 410
"""


# One parent lets the HTTP layer catch every expected failure and nothing else.
class ScoringError(Exception):
    """Parent of all expected failures."""


# The caller can repair this one, so the message must say how.
class InvalidInput(ScoringError):
    """The request holds something the model cannot score."""


# Not found and not yours look the same on purpose: the difference would leak who has a score.
class ScoreNotFound(ScoringError):
    """There is no score with this id for this client."""


# A second meaning for one key is a bug in the client, and hiding it would lose a request.
class KeyReused(ScoringError):
    """The retry key was already used with other inputs."""


# A late retry must not bring back data that the client asked to erase.
class ScoreErased(ScoringError):
    """The score behind this retry key was erased by its owner."""
