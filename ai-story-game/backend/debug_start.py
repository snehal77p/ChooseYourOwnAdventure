import httpx, json
BASE='http://127.0.0.1:8001'
try:
    token = open('token_smoke.txt').read().strip()
except Exception as e:
    print('token read error', e)
    token = None
headers = {'Authorization': f'Bearer {token}'} if token else {}
print('Calling /start-game with headers:', headers)
try:
    r = httpx.post(f"{BASE}/start-game", headers=headers, timeout=10)
    print('status', r.status_code)
    try:
        print(json.dumps(r.json(), indent=2))
    except Exception:
        print(r.text)
except Exception as e:
    print('request error', e)
