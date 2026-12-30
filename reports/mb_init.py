import httpx
c = httpx.Client(base_url="http://mb-preview:3000", timeout=60)
tok = c.get("/api/session/properties").json()["setup-token"]
sid = c.post("/api/setup", json={"token": tok, "user": {"email": "preview@example.com", "password": "Preview-pass-123!", "first_name": "Preview", "last_name": "User"}, "prefs": {"site_name": "Algo Trader", "allow_tracking": False}}).json()["id"]
h = {"X-Metabase-Session": sid}
admin = next(g["id"] for g in c.get("/api/permissions/group", headers=h).json() if g["name"] == "Administrators")
open("/work/reports/.mbkey", "w").write(c.post("/api/api-key", headers=h, json={"name": "setup", "group_id": admin}).json()["unmasked_key"])
print("preview admin + key ready")
