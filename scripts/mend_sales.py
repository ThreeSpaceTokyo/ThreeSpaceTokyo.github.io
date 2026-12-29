"""Refresh Tokyo-day totals only. Never log or upload individual orders."""
import json, os, re, urllib.request
from datetime import datetime, timedelta, timezone
from square_api import Square

TZ = timezone(timedelta(hours=9))
ENDPOINT = "https://three-space-metrics.liuxx479.workers.dev/daily"


def totals(sq, now):
    start = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=89)
    days = {(start+timedelta(days=i)).date().isoformat(): [0,0,0] for i in range(90)}
    body = {"location_ids":[sq.location_id], "limit":500, "query":{
        "filter":{"state_filter":{"states":["COMPLETED"]},
                  "date_time_filter":{"closed_at":{"start_at":start.isoformat(),"end_at":now.isoformat()}}},
        "sort":{"sort_field":"CLOSED_AT","sort_order":"DESC"}}}
    while True:
        try:
            data = sq.call("POST", "/orders/search", body)
        except RuntimeError as e:
            raise SystemExit(str(e).split(": ",1)[0]) from None
        for order in data.get("orders", []):
            if order.get("state")!="COMPLETED" or not any(t.get("amount_money",{}).get("amount",0)>0 for t in order.get("tenders",[])):
                continue
            lines = [li for li in order.get("line_items",[]) if re.match(r"^mend\s*tokyo\b",li.get("name",""),re.I)
                     and li.get("total_money",{}).get("currency")=="JPY" and li["total_money"]["amount"]>0]
            if not lines:
                continue
            day = datetime.fromisoformat(order["closed_at"].replace("Z","+00:00")).astimezone(TZ).date().isoformat()
            row = days[day]
            row[0] += 1
            row[1] += sum(int(li["quantity"]) for li in lines)
            row[2] += sum(li["total_money"]["amount"] for li in lines)
        if not data.get("cursor"):
            break
        body["cursor"]=data["cursor"]
    return [[day,*values] for day,values in days.items()]


if __name__=="__main__":
    rows=totals(Square(),datetime.now(TZ))
    request=urllib.request.Request(os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"]+"&audience=three-space-metrics",
        headers={"Authorization":"Bearer "+os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})
    with urllib.request.urlopen(request,timeout=20) as r:
        token=json.load(r)["value"]
    upload=urllib.request.Request(ENDPOINT,data=json.dumps(rows).encode(),
        headers={"User-Agent":"ThreeSpaceTokyo-Reporting/1.0","Authorization":"Bearer "+token,"Content-Type":"application/json"})
    with urllib.request.urlopen(upload,timeout=45) as r:
        if r.status!=204:
            raise SystemExit("Unexpected analytics response")
    print("Private daily totals refreshed")
