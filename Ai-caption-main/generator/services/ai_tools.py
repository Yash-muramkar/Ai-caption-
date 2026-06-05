from .groq_service import generate_instagram_caption


TOOL_PROMPTS = {
    "hashtags": "Generate 12 high-converting hashtags. Return only hashtags.",
    "bio": "Generate a concise social media bio with a premium SaaS tone.",
    "hook": "Generate 8 short reel hooks. Make each hook scroll-stopping.",
    "cta": "Generate 8 calls to action for this content.",
}


def build_caption_prompt(visual_text, ocr_text, options):
    return f"""
VISUAL CONTEXT:
{visual_text}

TEXT EXTRACTED FROM MEDIA:
{ocr_text}

CAPTION REQUIREMENTS:
- Tone: {options.get("tone", "friendly")}
- Length: {options.get("length", "medium")}
- Platform: {options.get("platform", "instagram")}
- Language: {options.get("language", "English")}
- Emoji level from 0 to 5: {options.get("emoji_level", 2)}
- Include a natural CTA when useful.
- Avoid hallucinating contact details. Use only contact details visible in OCR.
"""


def generate_ai_tool(tool, topic, options=None):
    instruction = TOOL_PROMPTS.get(tool)
    if not instruction:
        raise ValueError("Unsupported AI tool.")
    options = options or {}
    prompt = f"""
{instruction}

TOPIC:
{topic}

STYLE:
Tone: {options.get("tone", "friendly")}
Platform: {options.get("platform", "instagram")}
Language: {options.get("language", "English")}
Emoji level: {options.get("emoji_level", 2)}
"""
    return generate_instagram_caption(prompt)
