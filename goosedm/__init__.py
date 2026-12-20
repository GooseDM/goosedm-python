"""The official GooseDM SDK for Python. No dependencies, Python 3.9 and up.

    from goosedm import GooseDM
    goose = GooseDM()  # reads GOOSEDM_API_KEY
    accounts = goose.list_accounts()["data"]

The methods between the "generated" markers are written by `node developers/generate.mjs` from src/docs.ts,
the same list the API docs, the OpenAPI file and the MCP server come from. Don't edit them by hand.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Optional

__all__ = ["GooseDM", "GooseDMError"]
__version__ = "1.0.0"


class GooseDMError(Exception):
    """Every failed request raises this. `code` is one of the codes in the API docs, such as "invalid" or "slow_down"."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def _part(value: str) -> str:
    return urllib.parse.quote(str(value), safe="")


class GooseDM:
    def __init__(self, api_key: Optional[str] = None, base_url: str = "https://goosedm.com", max_retries: int = 2, timeout: float = 30.0):
        """api_key is a key from goosedm.com/app/keys, starting gdm_. It defaults to the GOOSEDM_API_KEY environment variable."""
        key = api_key or os.environ.get("GOOSEDM_API_KEY")
        if not key:
            raise GooseDMError(0, "bad_key", "No API key. Make one at https://goosedm.com/app/keys and pass it as api_key, or set GOOSEDM_API_KEY.")
        self._key = key
        self._base = base_url.rstrip("/") + "/api/v1"
        self._retries = max_retries
        self._timeout = timeout

    def request(self, method: str, path: str, body: Optional[dict] = None, query: Optional[dict] = None) -> Any:
        """Calls any route of the API. The named methods below are the easier way."""
        if query:
            path += "?" + urllib.parse.urlencode(query)
        data = json.dumps(body).encode() if body is not None else None
        headers = {"Authorization": f"Bearer {self._key}", "Accept": "application/json", "User-Agent": f"goosedm-python/{__version__}"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        attempt = 0
        while True:
            req = urllib.request.Request(self._base + path, data=data, method=method, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=self._timeout) as res:
                    raw = res.read()
                    return json.loads(raw) if raw else None
            except urllib.error.HTTPError as e:
                with e:
                    # The limit is per minute, so "too many requests" waits long enough for room to free up.
                    if e.code == 429 and attempt < self._retries:
                        wait = float(e.headers.get("Retry-After") or 10 * 3 ** attempt)
                    elif e.code >= 500 and method == "GET" and attempt < self._retries:
                        wait = 2 ** attempt
                    else:
                        try:
                            error = json.loads(e.read())["error"]
                        except Exception:
                            error = {"code": "error", "message": f"GooseDM answered {e.code}."}
                        raise GooseDMError(e.code, error["code"], error["message"]) from None
                time.sleep(wait)
                attempt += 1
            except (urllib.error.URLError, OSError) as e:
                # Timeouts and dropped connections too. Only reads are tried again, so a create is never sent twice.
                if method == "GET" and attempt < self._retries:
                    time.sleep(0.5 * 2 ** attempt)
                    attempt += 1
                    continue
                raise GooseDMError(0, "network", f"Couldn't reach GooseDM: {getattr(e, 'reason', e)}") from None

    # <generated>
    def get_usage(self, **query: str) -> dict:
        """Your plan and usage. Your plan, what it allows, and how many first DMs went out this calendar month (UTC)."""
        return self.request("GET", "/me", query=query)

    def list_accounts(self, **query: str) -> dict:
        """List connected accounts. The Instagram accounts connected to GooseDM. Connect more at goosedm.com."""
        return self.request("GET", "/accounts", query=query)

    def get_account(self, account_id: str, **query: str) -> dict:
        """Get an account. One connected account. Status is "reconnect" when Instagram has signed it out and nothing is sending."""
        return self.request("GET", f"/accounts/{_part(account_id)}", query=query)

    def set_test_mode(self, account_id: str, **fields: Any) -> dict:
        """Turn test mode on or off. In test mode, comments are matched and recorded but nothing is sent to Instagram. Messages already waiting are held until it's turned off. test_mode is the only field this takes."""
        return self.request("PATCH", f"/accounts/{_part(account_id)}", fields)

    def list_test_runs(self, account_id: str, **query: str) -> dict:
        """Who test mode would have messaged. The 50 newest comments caught in test mode, and which automation would have answered each."""
        return self.request("GET", f"/accounts/{_part(account_id)}/test-runs", query=query)

    def disconnect_account(self, account_id: str) -> None:
        """Disconnect an account. Stops all messages and deletes the account's automations and records from GooseDM. It can't be undone."""
        return self.request("DELETE", f"/accounts/{_part(account_id)}")

    def list_automations(self, account_id: str, **query: str) -> dict:
        """List automations. An account's automations, newest first, with their numbers."""
        return self.request("GET", f"/accounts/{_part(account_id)}/automations", query=query)

    def create_automation(self, account_id: str, **fields: Any) -> dict:
        """Create an automation. Starts replying to matching comments straight away, unless enabled is false. Comments made before it existed are never messaged."""
        return self.request("POST", f"/accounts/{_part(account_id)}/automations", fields)

    def list_recent_posts(self, account_id: str, **query: str) -> dict:
        """List recent posts. The account's 25 newest Instagram posts, to pick a media_id for an automation."""
        return self.request("GET", f"/accounts/{_part(account_id)}/media", query=query)

    def get_post_stats(self, account_id: str, **query: str) -> dict:
        """Stats for each post. Comments, DMs sent, button taps and link clicks for each post, newest first. Creator plan and up."""
        return self.request("GET", f"/accounts/{_part(account_id)}/posts", query=query)

    def get_daily_stats(self, account_id: str, **query: str) -> dict:
        """Numbers for each day. Comments, DMs sent, button taps and link clicks for each of the last 90 days (UTC), oldest first, across all the account's posts. Each step counts on the day it happened. Every plan."""
        return self.request("GET", f"/accounts/{_part(account_id)}/daily", query=query)

    def list_activity(self, account_id: str, **query: str) -> dict:
        """What happened to each comment. The 100 newest comments that matched an automation, and what happened to each: state is queued, sent, tapped, clicked, failed or skipped. Failed and skipped ones carry the reason in plain words. Add ?only=problems for just those."""
        return self.request("GET", f"/accounts/{_part(account_id)}/activity", query=query)

    def retry_dm(self, run_id: str) -> None:
        """Try a failed DM again. Queues a first DM that didn't send, using the id from list_activity. Only works while can_retry is true: within 6 days of the comment, because Instagram allows no later reply."""
        return self.request("POST", f"/runs/{_part(run_id)}/retry")

    def get_automation(self, automation_id: str, **query: str) -> dict:
        """Get an automation. One automation."""
        return self.request("GET", f"/automations/{_part(automation_id)}", query=query)

    def update_automation(self, automation_id: str, **fields: Any) -> dict:
        """Change an automation. Send only the fields to change. Set enabled to false to pause it."""
        return self.request("PATCH", f"/automations/{_part(automation_id)}", fields)

    def delete_automation(self, automation_id: str) -> None:
        """Delete an automation. It stops replying straight away. Its numbers stay in your analytics, and links already sent keep working."""
        return self.request("DELETE", f"/automations/{_part(automation_id)}")
    # </generated>
