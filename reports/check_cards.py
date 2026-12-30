import httpx, os
c = httpx.Client(base_url="http://mb-preview:3000", headers={"x-api-key": os.environ["METABASE_API_KEY"]}, timeout=120)
coll = next(x["id"] for x in c.get("/api/collection").json() if x.get("name") == "Algo Trader")
items = c.get(f"/api/collection/{coll}/items", params={"models": "card"}).json()["data"]
dash = c.get(f"/api/collection/{coll}/items", params={"models": "dashboard"}).json()["data"]
print("cards", len(items), "dashboards", len(dash))
bad = 0
for it in items:
    r = c.post(f"/api/card/{it['id']}/query").json()
    if r.get("status") != "completed" or r.get("error"):
        bad += 1
        print("FAIL", it["name"], str(r.get("error"))[:200])
    else:
        rows = r["data"]["rows"]
        print("ok  ", it["name"][:58].ljust(58), "rows", len(rows), rows[0] if rows and len(rows[0]) <= 3 else "")
print("failed:", bad)
