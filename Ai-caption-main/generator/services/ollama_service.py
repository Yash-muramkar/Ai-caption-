import requests
from django.conf import settings


def generate_with_ollama(prompt):
    model = getattr(settings, "OLLAMA_MODEL", "instagram-caption-gen")

    try:
        response = requests.post(
            f"{settings.OLLAMA_URL}/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "stream": False
            },
            timeout=90
        )

        response.raise_for_status()

        data = response.json()
        return data.get("response", "").strip()

    except Exception as e:
        print("❌ OLLAMA FAILURE:", e)
        return None
