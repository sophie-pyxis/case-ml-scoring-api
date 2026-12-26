"""Keep scores in Amazon DynamoDB: the store for the cloud, optional.

What it does: fits the same `ScoreStore` port with a serverless key-value table.
Who calls it: aws_lambda.py in the cloud, and the store tests against a local emulator.
What it returns: `Record` objects, or None when there is nothing.

    put_if_free -> PutItem with a condition -> accepted -> None
                                            -> refused  -> existing item, in the same answer
"""

# DynamoDB refuses floats, so the score travels as a decimal number.
from decimal import Decimal

# TYPE_CHECKING is not used: the table arrives from outside, so boto3 is never imported here.
from typing import Any

# botocore raises this error when a condition fails; it is installed with boto3.
from botocore.exceptions import ClientError

# The record that travels between rules and stores.
from .service import Record


# The class name says which database is behind the port.
class DynamoStore:
    """A `ScoreStore` in one DynamoDB table with the key `pk`."""

    # boto3 builds its classes at run time and has no types, so Any is the honest type.
    def __init__(self, table: Any) -> None:
        """Keep the table that the caller has opened."""
        # The caller chooses region and credentials.
        self._table = table

    # Client and id form one key, so a foreign id leads nowhere and load spreads over partitions.
    @staticmethod
    def _key(client: str, score_id: str) -> str:
        """Return the partition key of a score."""
        # The id has a fixed length at the end, so two pairs can never give the same text.
        return f"{client}#{score_id}"

    # The heart of safe retries, in one network call.
    def put_if_free(self, record: Record, now: int) -> Record | None:
        """Save and return None, or return the live record that already has this id."""
        # Copy the fields and add the key.
        item = {**vars(record), "pk": self._key(record.client, record.id), "reasons": list(record.reasons)}
        # str first: Decimal(0.27) would store the long binary fraction.
        item["score"] = Decimal(str(record.score))
        # A refused condition is a normal answer here.
        try:
            # The call that writes.
            self._table.put_item(
                # The whole record.
                Item=item,
                # Free means missing, or dead but not yet swept by DynamoDB.
                ConditionExpression="attribute_not_exists(pk) OR expires_at <= :now",
                # The clock of the service, not of the database.
                ExpressionAttributeValues={":now": now},
                # Return the existing item with the refusal, so no second read can race with an expiry.
                ReturnValuesOnConditionCheckFailure="ALL_OLD",
            )
        # Every AWS failure arrives as the same class.
        except ClientError as error:
            # Throttling or missing permission must not look like a retry.
            if error.response["Error"]["Code"] != "ConditionalCheckFailedException":
                # Let the HTTP layer answer 500 and log it.
                raise
            # The answer uses the low-level format, for example {"S": "text"}.
            return self._record(self._plain(error.response["Item"]))
        # The write was accepted, so the id was free.
        return None

    # The resource interface converts types for us, except inside errors.
    @staticmethod
    def _plain(item: dict[str, Any]) -> dict[str, Any]:
        """Convert the low-level format of DynamoDB to Python values."""
        # Imported here, because only this rare path needs it.
        from boto3.dynamodb.types import TypeDeserializer

        # One converter for all fields.
        convert = TypeDeserializer().deserialize
        # Field by field, because the item itself has no type mark.
        return {name: convert(value) for name, value in item.items()}

    # The reverse of the conversion in put_if_free.
    @staticmethod
    def _record(item: dict[str, Any]) -> Record:
        """Build a Record from an item."""
        # An erased item has no score field.
        score = item.get("score")
        # The storage key is not part of the record.
        return Record(
            # Owner of the score.
            client=item["client"],
            # Public id of the score.
            id=item["id"],
            # Numbers come back as Decimal.
            created_at=int(item["created_at"]),
            # Same for the end date.
            expires_at=int(item["expires_at"]),
            # Missing after an erase.
            fingerprint=item.get("fingerprint", ""),
            # None keeps its meaning: erased.
            score=None if score is None else float(score),
            # Which weights were used.
            model_version=item["model_version"],
            # A tuple, as in a new record.
            reasons=tuple(item.get("reasons", ())),
        )

    # A read right after a write must see it, so eventual consistency is not enough.
    def get(self, client: str, score_id: str) -> Record | None:
        """Return the record of this client, even when it has expired."""
        # A consistent read costs twice an eventual one and avoids a false 404.
        answer = self._table.get_item(Key={"pk": self._key(client, score_id)}, ConsistentRead=True)
        # Without an item the answer has no "Item" field.
        return self._record(answer["Item"]) if "Item" in answer else None

    # The item stays, without anything about the person.
    def erase(self, client: str, score_id: str) -> None:
        """Remove score, fingerprint and reasons; do nothing when there is no record."""
        # A missing item is a normal case.
        try:
            # One call, so there is no moment with half an erase.
            self._table.update_item(
                # The client is part of the key.
                Key={"pk": self._key(client, score_id)},
                # `score` and `reasons` go away with the fingerprint.
                UpdateExpression="REMOVE score, fingerprint, reasons",
                # Without this condition an unknown id would create an empty item.
                ConditionExpression="attribute_exists(pk)",
            )
        # Every AWS failure arrives as the same class.
        except ClientError as error:
            # Only "there was nothing" may pass in silence.
            if error.response["Error"]["Code"] != "ConditionalCheckFailedException":
                # Everything else is a real fault.
                raise
