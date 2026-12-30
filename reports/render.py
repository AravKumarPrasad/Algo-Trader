import httpx, os
c = httpx.Client(base_url="http://mb-preview:3000", headers={"x-api-key": os.environ["METABASE_API_KEY"]}, timeout=120)
coll = next(x["id"] for x in c.get("/api/collection").json() if x.get("name") == "Algo Trader")
items = {i["name"]: i["id"] for i in c.get(f"/api/collection/{coll}/items", params={"models": "card"}).json()["data"]}
for name in ["3 · Go-live checks", "1 · Open paper positions", "4 · Why setups were not alerted (risk decisions)", "1 · P&L by module (latest session)"]:
    r = c.get(f"/api/pulse/preview_card_png/{items[name]}")
    fn = "/work/reports/preview/" + name.split(" · ")[1].split(" (")[0].replace(" ", "_").lower() + ".png"
    open(fn, "wb").write(r.content); print(r.status_code, fn, len(r.content))
