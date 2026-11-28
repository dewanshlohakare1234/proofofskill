import requests

B = "http://127.0.0.1:5000"
print("== HEALTH ==")
h = requests.get(B + "/api/health", timeout=20).json()
print(h)

print("\n== DEMO ANALYZE ==")
r = requests.post(B + "/api/analyze", json={"username": "demo"}, timeout=180)
d = r.json()
print(r.status_code, "axes:", [(a["label"], a["score"]) for a in d["graph"]["axes"]])

print("\n== CHALLENGES ==")
r = requests.post(B + "/api/challenges", json={"username": "demo"}, timeout=180)
c = r.json()
print(r.status_code, "engine:", c.get("engine"), "n:", len(c.get("challenges") or []))
for q in c.get("challenges") or []:
    print(" -", q.get("id"), q.get("type"), "|", (q.get("question") or "")[:95])

print("\n== SUBMIT ==")
ans = {str(q["id"]): "It uses a lock to protect shared state so concurrent writes do not race. I would add unit tests with mocks and edge cases, and wrap risky calls in try/except with retry." for q in c.get("challenges") or []}
r = requests.post(B + "/api/submit", json={"username": "demo", "answers": ans}, timeout=180)
s = r.json()
print(r.status_code, "proof:", s.get("proof_score"), "badge:", s.get("badge"), "avg:", s.get("challenge_avg"))
for res in s.get("results") or []:
    print("  Q%s %s -> %s/10" % (res.get("id"), res.get("type"), res.get("score")))

print("\n== PROFILE PAGE ==")
r = requests.get(B + "/p/demo", timeout=30)
print(r.status_code, len(r.text), "bytes")
print("\nE2E_DONE")