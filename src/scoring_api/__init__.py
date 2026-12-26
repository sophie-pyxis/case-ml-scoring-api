"""A small credit-risk model behind an API that is safe to retry.

What it does: marks this folder as a package; the parts are imported by their own names.
Who calls it: Python, on the first `import scoring_api`.
What it returns: nothing. Nothing runs here, so an import never opens a file or a connection.

    HTTP adapter -> http_rules -> service (the rules) -> store port -> SQLite or DynamoDB
                                     |
                                     +-> model (JSON weights)
"""
