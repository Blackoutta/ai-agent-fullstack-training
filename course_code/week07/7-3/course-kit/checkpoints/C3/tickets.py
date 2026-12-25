"""C3 reference: priority filtering with preserved list behavior."""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "fixtures" / "tickets.json"


def list_tickets(params, tenant):
    try:
        page = int(params.get("page", "1"))
        page_size = int(params.get("page_size", "20"))
        if page < 1 or not 1 <= page_size <= 100:
            raise ValueError("pagination")
    except (ValueError, TypeError):
        return 400, {"error": {"code": "INVALID_PAGINATION"}}
    rows = [row for row in json.loads(DATA.read_text(encoding="utf-8")) if row["tenant_id"] == tenant]
    rows.sort(key=lambda row: (-row["created_at"], row["id"]))
    if "priority" in params:
        priority = params["priority"]
        if priority not in ("low", "medium", "high"):
            return 400, {"error": {"code": "INVALID_PRIORITY"}}
        rows = [row for row in rows if row["priority"] == priority]
    total = len(rows)
    begin = (page - 1) * page_size
    return 200, {"items": rows[begin:begin + page_size], "total": total, "page": page, "page_size": page_size}
