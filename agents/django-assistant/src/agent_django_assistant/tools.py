"""Tool definitions for django-assistant."""

from __future__ import annotations

import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from agent_engine_sdk_adk import App
from pymongo import MongoClient
from pymongo.errors import PyMongoError

# Match the database, collection, and index that Django set up.
DATABASE_NAME = "chatsite"
COLLECTION_NAME = "help_articles"
SEARCH_INDEX_NAME = "help_articles_search"

_client: MongoClient | None = None


def _articles():
    global _client
    # Create the MongoDB client on the first search and reuse it afterward.
    if _client is None:
        _client = MongoClient(
            os.environ["MONGODB_URI"],
            appname="devrel-tutorial-python-django-memory-content",
            serverSelectionTimeoutMS=5000,
        )
    return _client[DATABASE_NAME][COLLECTION_NAME]


def register(app: App) -> None:
    @app.tool()
    def get_current_date(timezone_name: str = "UTC") -> str:
        """Return today's date in ISO 8601 format for an IANA timezone."""
        try:
            timezone = ZoneInfo(timezone_name)
        except ZoneInfoNotFoundError:
            return json.dumps(
                {
                    "error": f"Unknown timezone: {timezone_name}",
                    "hint": "Use an IANA timezone like America/Los_Angeles.",
                }
            )
        return datetime.now(timezone).date().isoformat()

    @app.tool()
    def search_help_articles(query: str) -> str:
        """Search the store's help articles and return the best matches."""
        # Search both fields and return only the title and body of each match.
        pipeline = [
            {
                "$search": {
                    "index": SEARCH_INDEX_NAME,
                    "text": {"query": query, "path": ["title", "body"]},
                }
            },
            {"$limit": 3},
            {"$project": {"_id": 0, "title": 1, "body": 1}},
        ]
        try:
            articles = list(_articles().aggregate(pipeline))
        except PyMongoError:
            # Return a tool error that Ivy can handle in her reply.
            return json.dumps({"error": "Help articles are unavailable."})
        return json.dumps({"articles": articles})
