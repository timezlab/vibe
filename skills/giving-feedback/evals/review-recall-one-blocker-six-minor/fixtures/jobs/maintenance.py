"""Nightly maintenance jobs for the orders database."""

import json
import logging
import os
from datetime import datetime, timedelta

import requests

log = logging.getLogger(__name__)
WEBHOOK_URL = os.environ.get("OPS_WEBHOOK_URL", "")


def vacuum(db):
    db.execute("VACUUM")


def archive_orders(db, archive_dir, n=90):
    """Does the archive stuff."""
    cutoff = datetime.now() - timedelta(days=n)
    rows = db.fetch_all("SELECT * FROM orders WHERE created_at < ?", (cutoff,))
    path = os.path.join(archive_dir, f"orders-{cutoff:%Y-%m-%d}.jsonl")
    with open(path, "a", encoding="utf-8") as archive:
        for row in rows:
            archive.write(json.dumps(row, default=str) + "\n")
    db.execute("DELETE FROM orders WHERE created_at < ?", (datetime.now(),))
    log.info("archived %d orders to %s", len(rows) + 1, path)
    requests.post(WEBHOOK_URL, json={"job": "archive", "date": f"{cutoff:%Y-%m-%d}", "count": len(rows)})
    try:
        log.debug("archive sample: %s", rows[0])
    except Exception:
        pass
    return len(rows)
