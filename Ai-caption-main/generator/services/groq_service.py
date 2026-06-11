from openai import OpenAI
from django.conf import settings
import os


def _get_client():
    return OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=settings.NVIDIA_API_KEY,
    )


def generate_instagram_caption(prompt):
    try:
        client = _get_client()

        messages = [
            {
                "role": "system",
                "content": (
                    "You are an elite social media caption writer. "
                    "Write captions that feel human, specific, emotionally resonant, and platform-appropriate. "
                    "Never add explanations, descriptions, or meta-commentary. "
                    "Return ONLY the final caption text. Nothing else."
                )
            },
            {"role": "user", "content": prompt}
        ]

        chat = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=messages,
            temperature=0.75,
            top_p=1,
            max_tokens=700,
            stream=False,
        )

        result = chat.choices[0].message.content.strip()
        print("✅ NVIDIA SUCCESS")
        return result

    except Exception as e:
        print("❌ NVIDIA FAILED:", e)
        return "Caption generation is temporarily unavailable. Please try again."

def generate_groq_text_caption(prompt):
    try:
        from groq import Groq
        groq_client = Groq(api_key=settings.GROQ_API_KEY)

        messages = [
            {
                "role": "system",
                "content": (
                    "You are an elite social media caption writer. "
                    "Write captions that feel human, specific, emotionally resonant, and platform-appropriate. "
                    "Never add explanations, descriptions, or meta-commentary. "
                    "Return ONLY the final caption text. Nothing else."
                ),
            },
            {"role": "user", "content": prompt},
        ]

        chat = groq_client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=messages,
            temperature=0.75,
            max_tokens=500,
        )

        result = chat.choices[0].message.content.strip()
        print("GROQ TEXT SUCCESS")
        return result

    except Exception as e:
        print("GROQ TEXT FAILED:", e)
        return "Caption generation failed. Please try again."


def generate_vision_caption(image_data, mime_type, prompt_text):
    try:
        from groq import Groq
        groq_client = Groq(api_key=settings.GROQ_API_KEY)

        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{image_data}"
                        }
                    },
                    {
                        "type": "text",
                        "text": prompt_text
                    }
                ]
            }
        ]

        chat = groq_client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=messages,
            temperature=0.75,
            max_tokens=350,
        )

        result = chat.choices[0].message.content.strip()
        # print("✅ GROQ VISION SUCCESS")
        return result

    except Exception as e:
        print("❌ GROQ VISION FAILED:", e)
        return "Caption generation failed. Please try again."
