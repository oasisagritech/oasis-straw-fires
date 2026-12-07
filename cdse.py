"""Copernicus Data Space (Sentinel Hub) helper: OAuth token and Statistical API."""
import json, time, urllib.request, urllib.parse
ENV = dict(l.strip().split("=", 1) for l in open(".env") if "=" in l)
_tok = {"t": None, "exp": 0}
def token():
    if time.time() < _tok["exp"] - 60: return _tok["t"]
    data = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": ENV["CDSE_CLIENT_ID"], "client_secret": ENV["CDSE_CLIENT_SECRET"]}).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request("https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token", data=data)))
    _tok.update(t=r["access_token"], exp=time.time() + r["expires_in"]); return _tok["t"]
def post(path, body):
    req = urllib.request.Request("https://sh.dataspace.copernicus.eu" + path, data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + token(), "Content-Type": "application/json", "Accept": "application/json"})
    try: return json.load(urllib.request.urlopen(req, timeout=600))
    except urllib.error.HTTPError as e: raise SystemExit(f"HTTP {e.code}: {e.read().decode()[:800]}")
if __name__ == "__main__":
    print("token ok, length", len(token()))
