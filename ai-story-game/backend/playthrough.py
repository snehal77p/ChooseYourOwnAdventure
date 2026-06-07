import httpx
import sys

BASE = "http://127.0.0.1:8001"
USER = {
    "username": "smokeuser",
    "email": "smoke@example.com",
    "password": "TestPass123!",
}


def login(client):
    response = client.post(f"{BASE}/login", json={"email": USER["email"], "password": USER["password"]})
    if response.status_code == 200:
        token = response.json().get("access_token")
        if token:
            return token
    print("Login failed:", response.status_code, response.text)
    return None


def signup(client):
    response = client.post(f"{BASE}/signup", json=USER)
    if response.status_code == 200:
        print("Created user", response.json().get("username"))
        return True
    if response.status_code == 400 and "already" in response.text.lower():
        print("User already exists, continuing with login.")
        return True
    print("Signup failed:", response.status_code, response.text)
    return False


def play_game(client, headers):
    response = client.post(f"{BASE}/start-game", headers=headers)
    print("start-game ->", response.status_code, response.text)
    if response.status_code != 200:
        return False
    story_data = response.json()

    for step in range(1, 4):
        story = story_data.get("story")
        choices = story_data.get("choices", [])
        completed = story_data.get("completed", False)
        print(f"\nStep {step} story:\n", story)
        print("Choices:", choices, "Completed:", completed)

        if completed:
            print("Game completed successfully.")
            return True

        if not choices:
            print("No choices returned, aborting.")
            return False

        choice = choices[0]
        print("Choosing:", choice)
        response = client.post(f"{BASE}/next-story", json={"choice": choice}, headers=headers)
        print(f"next-story ({step}) ->", response.status_code, response.text)
        if response.status_code != 200:
            return False
        story_data = response.json()

    completed = story_data.get("completed", False)
    print("Final completed state:", completed)
    return completed


with httpx.Client(timeout=30.0) as client:
    if not signup(client):
        sys.exit(1)

    token = login(client)
    if not token:
        sys.exit(1)

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    success = play_game(client, headers)
    if not success:
        print("Playthrough failed.")
        sys.exit(1)
    print("Playthrough finished successfully.")
