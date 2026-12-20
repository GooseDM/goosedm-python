"""Print last week's comments, DMs, taps and link clicks for every connected account, and any DMs that failed.

Run: GOOSEDM_API_KEY=gdm_... python weekly_report.py
"""
from goosedm import GooseDM

goose = GooseDM()
for account in goose.list_accounts()["data"]:
    week = goose.get_daily_stats(account["id"])["data"][-7:]
    total = {k: sum(day["stats"][k] for day in week) for k in ("comments", "dms_sent", "taps", "link_clicks")}
    rate = f"{total['link_clicks'] / total['dms_sent']:.0%}" if total["dms_sent"] else "n/a"
    print(f"@{account['username']}: {total['comments']} comments, {total['dms_sent']} DMs, {total['taps']} taps, "
          f"{total['link_clicks']} link clicks ({rate} of DMs clicked)")
    for run in goose.list_activity(account["id"])["data"]:
        if run["state"] == "failed":
            print(f"  failed for @{run['username']}: {run['reason']}" + ("  (can be retried)" if run["can_retry"] else ""))
