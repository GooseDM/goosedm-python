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
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Optional

__all__ = ["GooseDM", "GooseDMError"]
__version__ = "1.1.0"


class GooseDMError(Exception):
    """Every failed request raises this. `code` is one of the codes in the API docs, such as "invalid" or "slow_down"."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


class _NoRedirects(urllib.request.HTTPRedirectHandler):
    """urllib would follow a redirect with the Authorization header still on, even to another site. The API never redirects."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_open = urllib.request.build_opener(_NoRedirects).open


def _part(value: str) -> str:
    return urllib.parse.quote(str(value), safe="")


class GooseDM:
    def __init__(self, api_key: Optional[str] = None, base_url: str = "https://goosedm.com", max_retries: int = 2, timeout: float = 30.0):
        """api_key is a key from goosedm.com/app/keys, starting gdm_. It defaults to the GOOSEDM_API_KEY environment variable."""
        key = api_key or os.environ.get("GOOSEDM_API_KEY")
        if not key:
            raise GooseDMError(0, "bad_key", "No API key. Make one at https://goosedm.com/app/keys and pass it as api_key, or set GOOSEDM_API_KEY.")
        base = base_url.rstrip("/")
        # The key goes in every request, so it's only ever sent encrypted, or to this computer for testing.
        if not re.match(r"https://|http://(localhost|127\.0\.0\.1)(:\d+)?$", base):
            raise GooseDMError(0, "bad_base_url", "base_url has to start with https://, so your API key is never sent unencrypted.")
        self._key = key
        self._base = base + "/api/v1"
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
                with _open(req, timeout=self._timeout) as res:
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

    def get_starter_questions(self, account_id: str, **query: str) -> dict:
        """Get starter questions. The starter questions (Instagram calls them Ice Breakers) people see when they open a new chat with the account, and the automation each one starts."""
        return self.request("GET", f"/accounts/{_part(account_id)}/starters", query=query)

    def set_starter_questions(self, account_id: str, **fields: Any) -> dict:
        """Set starter questions. Replaces the starter questions: up to 4, each starting one of the account's automations with trigger starter when tapped. Instagram is updated straight away; if it refuses, nothing changes and the error is instagram_refused. Send an empty list to remove them."""
        return self.request("PUT", f"/accounts/{_part(account_id)}/starters", fields)

    def list_recent_posts(self, account_id: str, **query: str) -> dict:
        """List recent posts. The account's 25 newest Instagram posts, to pick a media_id for an automation."""
        return self.request("GET", f"/accounts/{_part(account_id)}/media", query=query)

    def get_post_stats(self, account_id: str, **query: str) -> dict:
        """Stats for each post. Comments, DMs sent, button taps and link clicks for each post, newest first. Every plan."""
        return self.request("GET", f"/accounts/{_part(account_id)}/posts", query=query)

    def get_daily_stats(self, account_id: str, **query: str) -> dict:
        """Numbers for each day. Comments, DMs sent, button taps and link clicks for each of the last 90 days, oldest first, across all the account's posts. Each step counts on the day it happened, in UTC unless you add ?tz=Europe/London. Every plan."""
        return self.request("GET", f"/accounts/{_part(account_id)}/daily", query=query)

    def get_analytics(self, account_id: str, **query: str) -> dict:
        """Analytics for an account. Comments matched, DMs sent, taps and link clicks for a range of days, each with the change on the range before; a daily and weekly series; the funnel from comment to click; when comments come in (day by hour, in your time zone) and your best windows, once there are 30 comments over 5 different days (best_windows is empty until then); a year of DMs sent with your streaks; posts and automations ranked; your keenest fans; badges; and plain-English notes on what's working. From GooseDM's own records, test mode left out. Under instagram, Instagram's own numbers for your account: reach, views, accounts engaged, interactions, profile visits and followers with the change on the range before, each day (UTC), each recent post and reel's reach, views, saves and shares, and your audience: followers online by hour, age, gender, top countries and cities (from 100 followers). These are fetched every 6 hours and kept, so they go back further than Instagram's own 30 days; instagram.available is false, with the reason, when Instagram hasn't allowed it. Posts are listed on every plan (posts.locked is true only if your plan doesn't include them). Add ?days=7 and ?tz=Europe/London."""
        return self.request("GET", f"/accounts/{_part(account_id)}/analytics", query=query)

    def get_all_analytics(self, **query: str) -> dict:
        """Analytics for all your accounts. The same as get_analytics, for all your connected accounts together."""
        return self.request("GET", "/analytics", query=query)

    def refresh_instagram_insights(self, account_id: str) -> dict:
        """Refresh Instagram numbers. Fetches the account's Instagram numbers (reach, views, followers, posts and audience) now, instead of waiting for the next refresh, which happens every 6 hours. Once every 30 minutes at most: sooner answers 409 too_soon. status is ok, not_granted (Instagram hasn't allowed GooseDM to read insights: connect again and allow it), reconnect or failed, with the reason in plain words. Read the numbers with get_analytics."""
        return self.request("POST", f"/accounts/{_part(account_id)}/insights/refresh")

    def list_activity(self, account_id: str, **query: str) -> dict:
        """What happened to each comment. The 100 newest comments that matched an automation, and what happened to each: state is queued, sent, tapped, clicked, failed or skipped. Failed and skipped ones carry the reason in plain words. Add ?only=problems for just those, or ?limit=10 for fewer. To watch one automation, add ?automation=, ?since= and ?include_test=true."""
        return self.request("GET", f"/accounts/{_part(account_id)}/activity", query=query)

    def get_queue(self, account_id: str, **query: str) -> dict:
        """Sending this hour. How many first DMs and Inbox replies went out in the last hour, how many are waiting, and the hourly limit Instagram allows. Anything over the limit waits in the queue and goes out by itself as soon as Instagram allows: nobody is skipped. all_sent_by is roughly when the last waiting one will go (null when none wait, or while held is true: in test mode or when the account needs connecting again). too_late is how many of them would by then be past Instagram's 7 days and won't send."""
        return self.request("GET", f"/accounts/{_part(account_id)}/queue", query=query)

    def list_emails(self, account_id: str, **query: str) -> dict:
        """Emails people sent you. Emails people replied with when an automation asked for one (ask_email), newest first, up to 1,000. Only you can see them. Disconnecting the account deletes them."""
        return self.request("GET", f"/accounts/{_part(account_id)}/emails", query=query)

    def delete_email(self, email_id: str) -> None:
        """Delete an email. Deletes one collected email for good, for example when someone asks you to forget them. Uses the id from list_emails."""
        return self.request("DELETE", f"/emails/{_part(email_id)}")

    def retry_dm(self, run_id: str) -> None:
        """Try a failed DM again. Queues a first DM that didn't send, using the id from list_activity. Only works while can_retry is true: within 6 days of the comment, because Instagram allows no later reply."""
        return self.request("POST", f"/runs/{_part(run_id)}/retry")

    def list_conversations(self, account_id: str, **query: str) -> dict:
        """List DM conversations. The account's 100 newest DM conversations in the Inbox, with who, the last message, unread count, tag and the automations they came through. Archived ones are left out unless asked for. Add ?filter=unread, hot_lead, got_link or archived, and ?q= to search usernames and messages."""
        return self.request("GET", f"/accounts/{_part(account_id)}/conversations", query=query)

    def get_conversation(self, conversation_id: str, **query: str) -> dict:
        """Read a conversation. One conversation with its 200 newest messages, oldest first, under messages. Reading it marks it read. A message's note says what it was when it isn't text, such as "Sent a photo"."""
        return self.request("GET", f"/conversations/{_part(conversation_id)}", query=query)

    def tag_conversation(self, conversation_id: str, **fields: Any) -> dict:
        """Tag a conversation. Marks a conversation as a hot lead, as having got the link, or archived. tag is the only field this takes."""
        return self.request("PATCH", f"/conversations/{_part(conversation_id)}", fields)

    def reply_to_conversation(self, conversation_id: str, **fields: Any) -> dict:
        """Reply in a conversation. Queues a DM reply. Instagram only allows one within 24 hours of the person's last message (see can_reply and reply_until), and it's refused in test mode. Replies count towards the hourly limit, so a busy account may send it a little later. Returns the message with state queued."""
        return self.request("POST", f"/conversations/{_part(conversation_id)}/replies", fields)

    def get_automation(self, automation_id: str, **query: str) -> dict:
        """Get an automation. One automation."""
        return self.request("GET", f"/automations/{_part(automation_id)}", query=query)

    def update_automation(self, automation_id: str, **fields: Any) -> dict:
        """Change an automation. Send only the fields to change. Set enabled to false to pause it."""
        return self.request("PATCH", f"/automations/{_part(automation_id)}", fields)

    def duplicate_automation(self, automation_id: str) -> dict:
        """Duplicate an automation. Makes a copy on the same account called "<name> (copy)", switched off, so it never answers comments by surprise. Change its post or words with update_automation, then set enabled to true. A copy of a next-post automation waits for your next post again."""
        return self.request("POST", f"/automations/{_part(automation_id)}/duplicate")

    def preview_rewind(self, automation_id: str, **query: str) -> dict:
        """Who already commented. For a comment automation on one post: how many people commented a matching word on that post in the last 6 days and haven't had a DM from it, so could be messaged now with rewind_automation. Sends nothing. Instagram and Facebook allow a reply up to 7 days after a comment, and a day is left for the queue. Reads up to the post's 200 newest comments (capped is true when there were more). available is false, with the reason, for other automations or one that's off."""
        return self.request("GET", f"/automations/{_part(automation_id)}/rewind", query=query)

    def rewind_automation(self, automation_id: str) -> dict:
        """Message people who already commented. Sends the automation's DM to the people preview_rewind counts, exactly as if they'd just commented: one reply per person per post, the hourly limit's queue, your plan's DMs and test mode all apply. Doing it again messages nobody twice. Check the count with preview_rewind first."""
        return self.request("POST", f"/automations/{_part(automation_id)}/rewind")

    def delete_automation(self, automation_id: str) -> None:
        """Delete an automation. It stops replying straight away. Its numbers stay in your analytics, and links already sent keep working."""
        return self.request("DELETE", f"/automations/{_part(automation_id)}")

    def get_referral(self, **query: str) -> dict:
        """Your referral link and its numbers. Your own link to share GooseDM, and how it's doing: browsers that opened it, sign-ups through it, how many of them pay, and each of the last 30 days (UTC). Counts and dates only, never who signed up. Nobody pays yet, so paying is 0, and rewards are to be confirmed."""
        return self.request("GET", "/referral", query=query)

    def new_referral_code(self) -> dict:
        """Get a new referral link. Swaps your referral code for a new one. The old link stops working straight away. Your numbers so far stay."""
        return self.request("POST", "/referral/code")
    # </generated>
