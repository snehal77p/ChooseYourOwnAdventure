import os
import json
import random
import uuid
from typing import List
import httpx

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_API_URL = os.getenv("OPENAI_API_URL", "https://api.openai.com/v1/chat/completions")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")


async def generate_story_response(previous_story: str, choice: str, step_number: int) -> dict:
    # Build a compact prompt for a token-efficient story continuation.
    # Strong, unambiguous instructions so the model produces branch-consistent
    # story continuations and final endings that follow from the user's choice.
    if step_number == 1:
        instruction = (
            "You are an interactive story engine. Produce a concise opening scene (max 120 words)"
            " that establishes setting, tone, and an immediate problem. RETURN ONLY A SINGLE VALID JSON OBJECT."
            " The JSON MUST contain: 'story' (string), 'choices' (array of exactly 2 distinct strings), and 'completed' (false)."
            " Each choice must be an actionable, clearly different option that would plausibly lead to a different branch of the story."
            " Do not include any explanation, analysis, or text outside the JSON."
        )
        prompt = f"{instruction}\nResponse format: {{\"story\": string, \"choices\": [string, string], \"completed\": false}}"
    elif step_number < 3:
        instruction = (
            "You are an interactive story engine. Continue the story logically from the provided 'previous_story' and the specific 'choice' the user made."
            " Do not contradict earlier facts or introduce unrelated events. Keep the continuation under 120 words. RETURN ONLY A SINGLE VALID JSON OBJECT."
            " The JSON MUST contain: 'story' (string), 'choices' (array of exactly 2 distinct strings) and 'completed' (false)."
            " Each new choice must naturally follow the narrative and lead to a distinct branch. Do not add any extra text outside the JSON."
        )
        prompt = (
            f"{instruction}\nPrevious story: {previous_story}\nUser chose: {choice}\n"
            "Response format: {\"story\": string, \"choices\": [string, string], \"completed\": false}"
        )
    else:
        instruction = (
            "You are an interactive story engine. Produce a final ending consistent with the accumulated story and choices."
            " The ending must follow logically from the prior events and the user's most recent choice; do NOT provide a generic unrelated conclusion."
            " RETURN ONLY A SINGLE VALID JSON OBJECT. The JSON MUST contain: 'story' (string), 'choices' (an empty array), and 'completed' (true)."
            " Keep the ending concise (max 120 words) and avoid adding any explanatory text outside the JSON."
        )
        prompt = (
            f"{instruction}\nPrevious story: {previous_story}\nUser chose: {choice}\n"
            "Response format: {\"story\": string, \"choices\": [], \"completed\": true}"
        )

    payload = {
        "model": OPENAI_MODEL,
        "messages": [
            {"role": "system", "content": "You are a compact interactive story AI."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.9,
        "max_tokens": 220,
    }
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }
    # If no real API key is set, use a randomized local fallback for testing.
    if not OPENAI_API_KEY or OPENAI_API_KEY == "your_openai_api_key_here":
        # Provide multiple variations so each run is different and sensible.
        openings = [
            (
                "You wake at the edge of a foggy marsh, moonlight glinting on still water."
            ),
            (
                "Dawn has not yet come; you find yourself on a cracked path beside a frozen canal, a distant bell tolling."
            ),
            (
                "A battered map flutters in your hands as you step off a creaking pier into salty night air."
            ),
            (
                "You stumble into a ruined garden lit by lanterns; a locked iron gate stands ajar to one side."
            ),
            (
                "Cold wind pushes you toward an abandoned market square where something glimmers under a tarp."
            ),
        ]

        opening_choices = [
            ["Follow the narrow boardwalk", "Wade into the mist"],
            ["Inspect the tolling bell", "Follow the canal path"],
            ["Examine the map closely", "Search the pier for supplies"],
            ["Enter through the iron gate", "Circle the garden wall"],
            ["Lift the tarp", "Leave the square quietly"],
        ]

        follow_variants = [
            (
                "The boardwalk creaks; a distant lantern swings. A low hum whispers from the reeds."
            ),
            (
                "Lamp light reveals a figure in the distance. The wood beneath you smells of old seaweed."
            ),
        ]

        mist_variants = [
            (
                "Cold water laps your knees; shapes shift below the surface, then a soft voice calls your name."
            ),
            (
                "Thick mist hides a silhouette; something brushes your ankle and moves away toward a shadowed tree."
            ),
        ]

        endings = [
            (
                "Dawn breaks and the truth becomes clear: the map led you to a buried memory you keep always."
            ),
            (
                "With the final choice made, the road parts and you step into a quieter life, changed by that night."
            ),
            (
                "The festival lanterns dim; whatever you discovered will be a secret between you and the sea."
            ),
        ]

        if step_number == 1:
            idx = random.randrange(len(openings))
            return {
                "story": openings[idx],
                "choices": opening_choices[idx],
                "completed": False,
            }
        elif step_number == 2:
            # Branch based on the user's choice but choose a random variant for flavor
            if any(word in choice.lower() for word in ("follow", "boardwalk", "pier", "approach")):
                return {
                    "story": random.choice(follow_variants),
                    "choices": ["Approach the lantern", "Listen to the hum"],
                    "completed": False,
                }
            else:
                return {
                    "story": random.choice(mist_variants),
                    "choices": ["Call back", "Swim away quickly"],
                    "completed": False,
                }
        else:
            return {
                "story": random.choice(endings),
                "choices": [],
                "completed": True,
            }

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            # Add a random "flavor" hint to encourage variation between calls
            flavor = random.choice(["tense", "whimsical", "mysterious", "melancholic", "adventurous"])
            nonce = str(uuid.uuid4())
            payload_with_flavor = dict(payload)
            payload_with_flavor["messages"] = payload["messages"] + [{"role": "user", "content": f"Flavor: {flavor}. Nonce: {nonce}. Respond with the requested JSON only."}]
            response = await client.post(OPENAI_API_URL, json=payload_with_flavor, headers=headers)
            response.raise_for_status()
            result = response.json()

            text = ""
            if "choices" in result and len(result["choices"]) > 0:
                message = result["choices"][0].get("message", {})
                text = message.get("content", "")
            elif "text" in result:
                text = result["text"]
            else:
                raise ValueError("AI response missing expected content")
        except httpx.HTTPStatusError:
            # API returned an error (rate limit or similar) — fall back to deterministic local responses
            if step_number == 1:
                return {
                    "story": "You wake at the edge of a foggy marsh, moonlight glinting on still water.",
                    "choices": ["Follow the narrow boardwalk", "Wade into the mist"],
                    "completed": False,
                }
            elif step_number == 2:
                if "follow" in choice.lower():
                    return {
                        "story": "The boardwalk creaks; a distant lantern swings. A low hum whispers from the reeds.",
                        "choices": ["Approach the lantern", "Listen to the hum"],
                        "completed": False,
                    }
                else:
                    return {
                        "story": "Cold water laps your knees; shapes shift below the surface, then a soft voice calls your name.",
                        "choices": ["Call back", "Swim away quickly"],
                        "completed": False,
                    }
            else:
                return {
                    "story": "The tale closes as dawn breaks: whatever you faced, you carry its story onward.",
                    "choices": [],
                    "completed": True,
                }

    # Attempt to parse JSON from the model output.
    text = text.strip()
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        # Try to extract the JSON object from text.
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1:
            parsed = json.loads(text[start:end + 1])
        else:
            raise ValueError("Unable to parse JSON from AI response")

    # Normalize the response structure.
    story = parsed.get("story", "")
    choices = parsed.get("choices", [])
    completed = parsed.get("completed", False)

    if not isinstance(choices, list):
        choices = []
    return {
        "story": story.strip(),
        "choices": [str(c).strip() for c in choices][:2],
        "completed": bool(completed),
    }


async def generate_full_story() -> dict:
    """Generate a complete interactive story JSON structure matching the required schema.

    The returned dict contains title, setting, genre, introduction, decision1, decision2,
    decision3 and endings. The branching is generated such that total endings are between
    6 and 15. If OPENAI_API_KEY is configured, the function will call the OpenAI Chat
    Completions API with a strict JSON-only instruction; otherwise it will return a
    randomized local fallback story.
    """
    # Helper to choose branching sizes whose product is between 6 and 15
    def pick_branching():
        import math
        attempts = 0
        choices = [2, 3, 4]
        while attempts < 200:
            a = random.choice(choices)
            b = random.choice(choices)
            c = random.choice(choices)
            prod = a * b * c
            if 6 <= prod <= 15:
                return a, b, c
            attempts += 1
        # fallback to 2,3,2 = 12
        return 2, 3, 2

    def build_local_full():
        # Local deterministic-ish generator for testing when API key is missing or API fails.
        settings = [
            ("A shattered space station orbiting a dead world", "Space station"),
            ("A fog-choked coastal town clinging to ancient cliffs", "Haunted village"),
            ("A sun-baked city of brass and steam under a blood-red sky", "Steampunk desert"),
            ("Deep under the ocean in a drowned research colony", "Deep ocean colony"),
            ("A ruined temple swallowed by a green, whispering forest", "Ancient ruins"),
        ]
        genres = ["Mystery", "Thriller", "Adventure", "Sci-fi", "Survival", "Fantasy"]
        tones = ["Suspenseful", "Melancholic", "Hopeful", "Dark", "Emotional", "Whimsical"]
        main_goals = ["Save someone", "Solve a mystery", "Recover an artifact", "Prevent a catastrophe", "Escape danger"]

        setting, setting_tag = random.choice(settings)
        genre = random.choice(genres)
        tone = random.choice(tones)
        goal = random.choice(main_goals)
        title = f"{tone} of the {setting_tag}"

        a, b, c = pick_branching()

        # generate options and scenes
        def make_options(n, prefix=""):
            opts = []
            for i in range(n):
                id_char = chr(ord('A') + i)
                text = random.choice([
                    "Investigate the strange noise",
                    "Trust your instincts and move forward",
                    "Seek help from a nearby stranger",
                    "Hide and observe quietly",
                    "Search for tools or clues",
                    "Confront the source directly",
                ])
                opts.append({"id": id_char, "text": text})
            return opts

        # Build decision structures
        decision1_opts = make_options(a)

        decision2 = {}
        for opt in decision1_opts:
            decision2[opt["id"]] = {
                "scene": f"Following option {opt['id']}, the world shifts and a new dilemma appears.",
                "options": make_options(b, prefix=opt["id"]) ,
            }

        decision3 = {}
        for i, opt1 in enumerate(decision1_opts):
            for j in range(b):
                opt2_id = chr(ord('A') + j)
                key = opt1["id"] + opt2_id
                decision3[key] = {
                    "scene": f"At the crossroads of {key}, consequences of previous choices are clear.",
                    "options": make_options(c, prefix=key),
                }

        # Build endings for every full path
        endings = {}
        for opt1 in decision1_opts:
            for j in range(b):
                opt2_id = chr(ord('A') + j)
                for k in range(c):
                    opt3_id = chr(ord('A') + k)
                    key = opt1["id"] + opt2_id + opt3_id
                    endings[key] = {
                        "title": f"Ending {key}: {random.choice(['Redemption','Loss','Revelation','Sacrifice','Escape','Unmasked'])}",
                        "text": f"You reach conclusion {key}. Your earlier choices—{opt1['text']}, ...—have consequences that feel earned and personal."
                    }

        full = {
            "title": title,
            "setting": setting,
            "genre": genre,
            "introduction": f"{setting}. Your goal: {goal}. {tone} tone. A single clear hook draws you in.",
            "decision1": {
                "scene": "You stand at the beginning of your journey.",
                "options": decision1_opts,
            },
            "decision2": decision2,
            "decision3": decision3,
            "endings": endings,
        }
        return full

    if not OPENAI_API_KEY or OPENAI_API_KEY == "your_openai_api_key_here":
        return build_local_full()

    # If we have a real API key, ask the model to produce the full JSON structure
    flavor = random.choice(["tense", "whimsical", "mysterious", "melancholic", "adventurous"])
    nonce = str(uuid.uuid4())
    system = "You are a professional interactive fiction generator."
    user_instructions = (
        "Produce a complete interactive story as a single JSON object only. The JSON must follow this schema:\n"
        "{\n  \"title\": string,\n  \"setting\": string,\n  \"genre\": string,\n  \"introduction\": string,\n"
        "  \"decision1\": { \"scene\": string, \"options\": [ {\"id\": \"A\", \"text\": \"...\"}, ... ] },\n"
        "  \"decision2\": { \"A\": {\"scene\": string, \"options\": [...]}, ... },\n"
        "  \"decision3\": { \"AA\": {\"scene\": string, \"options\": [...]}, ... },\n"
        "  \"endings\": { \"AAA\": {\"title\": string, \"text\": string}, ... }\n}"
    )
    user_instructions += (
        "\nRequirements: exactly 3 decision depths; each decision may have 2-4 options. TOTAL endings (product of option counts) MUST be between 6 and 15.\n"
        "Ensure strong atmosphere, character motivations, logical progression, and that every ending feels earned. Return only JSON.\n"
        f"Flavor: {flavor}. Nonce: {nonce}."
    )

    payload = {
        "model": OPENAI_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user_instructions},
        ],
        "temperature": round(random.uniform(1.0, 1.2), 2),
        "max_tokens": 1200,
    }
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }

    # Ensure the API URL points to the chat completions endpoint
    api_url = OPENAI_API_URL
    if api_url.rstrip('/').endswith('/v1'):
        api_url = api_url.rstrip('/') + '/chat/completions'
    elif not api_url.endswith('/chat/completions'):
        # if a base v1 url was provided, append path
        if api_url.rstrip('/').endswith('/v1'):
            api_url = api_url.rstrip('/') + '/chat/completions'
        else:
            api_url = api_url.rstrip('/') + '/chat/completions'

    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            response = await client.post(api_url, json=payload, headers=headers)
            response.raise_for_status()
            result = response.json()
        except (httpx.HTTPStatusError, httpx.RequestError):
            # Fall back to local generator if API call fails
            return build_local_full()
        text = ""
        if "choices" in result and len(result["choices"]) > 0:
            message = result["choices"][0].get("message", {})
            text = message.get("content", "")
        elif "text" in result:
            text = result["text"]
        else:
            raise ValueError("AI response missing expected content")

    # Try to parse JSON out of model output
    text = text.strip()
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1:
            parsed = json.loads(text[start:end + 1])
        else:
            raise

    return parsed
