"""Refresh Tokyo-day totals only. Never log or upload individual orders."""
import json, os, re, urllib.request
from datetime import datetime, timedelta, timezone
from square_api import Square

TZ = timezone(timedelta(hours=9))
ENDPOINT = "https://three-space-metrics.liuxx479.workers.dev/daily"


def totals(sq, now):
    start = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=89)
    days = {(start+timedelta(days=i)).date().isoformat(): [0,0,0] for i in range(90)}
    from urllib.parse import urlencode

    def api(method, path, body=None):
        try:
            return sq.call(method, path, body)
        except RuntimeError as e:
            code = re.search(r"-> (\d+)", str(e))
            raise SystemExit("Square report request failed: " + (code[1] if code else "unknown")) from None

    # Count paid orders once even if fulfilment is still pending.
    query = {"location_id":sq.location_id, "begin_time":start.isoformat(),
             "end_time":now.isoformat(), "limit":100}
    payments = {}
    while True:
        data = api("GET", "/payments?" + urlencode(query))
        for p in data.get("payments", []):
            money = p.get("amount_money", {})
            if p.get("status") != "COMPLETED" or not p.get("order_id") or money.get("currency") != "JPY" or money.get("amount",0) <= 0:
                continue
            day = datetime.fromisoformat(p["created_at"].replace("Z","+00:00")).astimezone(TZ).date().isoformat()
            entry = payments.setdefault(p["order_id"], [day, 0])
            entry[0] = max(day, entry[0])
            entry[1] += money["amount"]
        if not data.get("cursor"):
            break
        query["cursor"] = data["cursor"]
    ids = list(payments)
    for i in range(0,len(ids),100):
        chunk = ids[i:i+100]
        orders = api("POST","/orders/batch-retrieve",{"order_ids":chunk,"location_id":sq.location_id}).get("orders",[])
        if len(orders) != len(chunk):
            raise SystemExit("Incomplete order lookup. Previous report retained.")
        for order in orders:
            day, amount = payments[order["id"]]
            if order.get("state") == "CANCELED" or amount < order.get("total_money",{}).get("amount",0):
                continue
            lines = [li for li in order.get("line_items",[]) if re.search(r"mend[\s_-]*tokyo",li.get("name",""),re.I)
                     and li.get("total_money",{}).get("currency")=="JPY" and li["total_money"]["amount"]>0]
            if not lines:
                continue
            row = days[day]
            row[0] += 1
            row[1] += sum(int(li["quantity"]) for li in lines)
            row[2] += sum(li["total_money"]["amount"] for li in lines)
    return [[day,*values] for day,values in days.items()]


if __name__=="__main__":
    rows=totals(Square(),datetime.now(TZ))
    request=urllib.request.Request(os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"]+"&audience=three-space-metrics",
        headers={"Authorization":"Bearer "+os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})
    with urllib.request.urlopen(request,timeout=20) as r:
        token=json.load(r)["value"]
    upload=urllib.request.Request(ENDPOINT,data=json.dumps(rows).encode(),
        headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"})
    with urllib.request.urlopen(upload,timeout=45) as r:
        if r.status!=204:
            raise SystemExit("Unexpected analytics response")
    print("Private daily totals refreshed")
