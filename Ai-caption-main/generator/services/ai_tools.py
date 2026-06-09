from .groq_service import generate_instagram_caption


TOOL_PROMPTS = {
    "hashtags": (
        "Generate exactly 15 targeted hashtags for this content. "
        "Mix popular (3-5M posts), niche (under 500K), and branded hashtags. "
        "Return ONLY hashtags, one per line, starting with #. Nothing else."
    ),
    "bio": "Generate a concise social media bio with a premium SaaS tone.",
    "hook": "Generate 8 short reel hooks. Make each hook scroll-stopping.",
    "cta": "Generate 8 calls to action for this content.",
}


def build_caption_prompt(visual_text, ocr_text, options):
    tone = options.get("tone", "friendly")
    length = options.get("length", "medium")
    platform = options.get("platform", "instagram")
    language = options.get("language", "English")
    emoji_level = options.get("emoji_level", 2)

    length_instruction = {
        "short": "Keep the caption under 50 words.",
        "medium": "Write 60–100 words.",
        "long": "Write 120–180 words.",
    }.get(length, "Write 60–100 words.")

    emoji_instruction = (
        "Use NO emojis." if emoji_level == 0 else
        f"Use maximum {emoji_level} emoji(s) — place them naturally, not decoratively."
    )

    return f"""You are an elite {platform} caption writer.

IMAGE DESCRIPTION (what AI saw in the image):
{visual_text}

TEXT VISIBLE IN IMAGE (OCR extracted):
{ocr_text}

REQUIREMENTS:
- Platform: {platform}
- Tone: {tone}
- Language: {language}
- {length_instruction}
- {emoji_instruction}
- If OCR text contains a brand name, tagline or message — use it as the base of the caption.
- Include contact details ONLY if they appear in the OCR section above. Do NOT hallucinate.
- Write like a real human — not an AI.
- Output ONLY the caption. Nothing else.
"""


def generate_ai_tool(tool, topic, options=None):
    instruction = TOOL_PROMPTS.get(tool)
    if not instruction:
        raise ValueError("Unsupported AI tool.")
    options = options or {}
    prompt = f"""{instruction}

TOPIC:
{topic}

STYLE:
Tone: {options.get("tone", "friendly")}
Platform: {options.get("platform", "instagram")}
Language: {options.get("language", "English")}
Emoji level: {options.get("emoji_level", 2)}
"""
    return generate_instagram_caption(prompt)