"""Lambda entry point: builds the real dependencies once per container."""

from __future__ import annotations

import logging
import os

import boto3

from .api import ScoringApi
from .model import Model
from .store import DynamoStore

logging.getLogger().setLevel(logging.INFO)
_api = ScoringApi(
    Model.load(), DynamoStore(boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"]))
)


def lambda_handler(event: dict, _context: object) -> dict:
    return _api.handle(event)
