import httpx
import sys

base = 'http://127.0.0.1:8001'
user = {"username": "smokeuser", "email": "smoke@example.com", "password": "TestPass123!"}

print('Starting smoke test against', base)

with httpx.Client(timeout=10.0) as client:
    try:
        r = client.post(f"{base}/signup", json=user)
        print('signup ->', r.status_code, r.text)
    except Exception as e:
        print('signup error ->', e)

    try:
        r = client.post(f"{base}/login", json={"email": user['email'], "password": user['password']})
        print('login ->', r.status_code, r.text)
        r.raise_for_status()
        data = r.json()
        token = data.get('access_token')
        if not token:
            print('No token returned:', data)
            sys.exit(1)
        with open('token_smoke.txt', 'w') as f:
            f.write(token)
        print('Login success — token saved to token_smoke.txt (sample):', token[:20] + '...')
    except Exception as e:
        print('login error ->', e)
        sys.exit(1)
