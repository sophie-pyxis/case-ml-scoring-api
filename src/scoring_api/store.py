"""Where scores live. The API depends on the protocol, so tests need no AWS account."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Protocol


class ScoreStore(Protocol):
    def add(self, item: dict) -> dict: ...
    def get(self, score_id: str) -> dict | None: ...
    def delete(self, score_id: str) -> None: ...


class DynamoStore:
    def __init__(self, table) -> None:
        self._table = table

    def add(self, item: dict) -> dict:
        """Insert once. A retry with the same id gets the stored item back."""
        record = json.loads(json.dumps(item), parse_float=Decimal)
        try:
            self._table.put_item(Item=record, ConditionExpression="attribute_not_exists(id)")
        except self._table.meta.client.exceptions.ConditionalCheckFailedException:
            return self.get(item["id"]) or item
        return item

    def get(self, score_id: str) -> dict | None:
        found = self._table.get_item(Key={"id": score_id}, ConsistentRead=True).get("Item")
        return json.loads(json.dumps(found, default=float)) if found else None

    def delete(self, score_id: str) -> None:
        self._table.delete_item(Key={"id": score_id})
