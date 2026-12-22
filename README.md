# GooseDM for Python

The official SDK for the [GooseDM API](https://goosedm.com/docs/api). Set up comment-to-DM automations for Instagram and Facebook Pages,
read per-post stats and retry failed DMs from Python. No dependencies, Python 3.9 and up.

```sh
pip install goosedm
```

## Quick start

Make an API key at [goosedm.com/app/keys](https://goosedm.com/app/keys) and set it as `GOOSEDM_API_KEY`.

```python
from goosedm import GooseDM

goose = GooseDM()  # or GooseDM(api_key="gdm_...")

account = goose.list_accounts()["data"][0]
post = goose.list_recent_posts(account["id"])["data"][0]

goose.create_automation(
    account["id"],
    name="Winter drop",
    keywords="link, price",
    media_id=post["id"],
    opening_text="Hey {username}, want the link?",
    opening_button="Send me the link",
    link_text="Here you go",
    link_button="Open the link",
    link_url="https://yourshop.com/winter",
)
```

## Errors

Every failed request raises `GooseDMError` with the HTTP `status`, a `code` from the
[docs](https://goosedm.com/docs/api#errors) and a plain-English `message`.

```python
from goosedm import GooseDMError

try:
    goose.update_automation(automation_id, link_url="not a link")
except GooseDMError as e:
    if e.code == "invalid":
        print(e.message)
```

"Too many requests" (429) is tried again twice, each time after the wait the API asks for (10 seconds), and so are server errors and
timeouts on reads. Change that with `max_retries`. Read methods take filters as keywords, such as
`goose.list_activity(account_id, only="problems")`.

## Every method

Every API action that answers with JSON is a method with the same name as in the [API docs](https://goosedm.com/docs/api): `list_automations`,
`create_automation`, `duplicate_automation`, `rewind_automation`, `get_analytics`, `list_activity`, `get_queue`,
`list_conversations`, `reply_to_conversation`, `list_emails` and the rest, plus `request(method, path, body)` for anything else (the emails CSV download has no method: `list_emails` has the same rows). They're made from the same list as the API docs and GooseDM's MCP server, so they always match.

MIT licence. GooseDM is a trading name of Sneakspot Ltd and isn't part of Meta or Instagram.
