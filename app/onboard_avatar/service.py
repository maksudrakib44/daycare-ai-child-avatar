import asyncio
import base64
from io import BytesIO

import httpx
from openai import OpenAI
from config import settings

# =====================================================================
# 1. SYSTEM-WIDE CONSTANTS & TOP 6 HIGH-ACCURACY EMOTION MODIFIERS
# =====================================================================
AVATAR_SIZE = "1024x1024"  # Mandated minimum resolution boundary for platform structures

# Configured strictly for face-only emoji assets across your 6 required states
EMOTION_MODIFIERS = {
    "neutral": "The face must have a calm, restful, and relaxed facial expression with soft natural lips and direct gentle eyes.",
    "happy": "The face must have a joyful, big radiant open-mouthed smile, with bright sparkling eyes reflecting absolute happiness.",
    "sad": "The face must have a distinct crying or sad pout expression, down-turned sad eyes, with soft cartoon teardrops streaming down the cheeks.",
    "surprised": "The face must have wide round open eyes, highly arched raised eyebrows, and a small round gasping open mouth 'O' shape of astonishment.",
    "angry": "The face must have lowered knit eyebrows forming a distinct cute cartoon mad scowl, with slightly puffed cheeks and a determined tight mouth.",
    "worried": "The face must have slightly upturned inner eyebrows, wide concerned eyes, and a small nervous wavy lip line of worry."
}

# Avatar type style modifiers - HIGHLY DISTINCTIVE and unique rendering specifications
AVATAR_STYLE_MODIFIERS = {
    "cartoon": (
        "CARTOON STYLE: Bright, vibrant colors, bold thick black outlines separating each color region, exaggerated expressive features "
        "with oversized eyes and mouth, cheerful and playful proportions. Use primary color saturation with light shading. "
        "Maintain all facial identity features but express them with cartoon exaggeration and energy."
    ),
    "watercolor": (
        "WATERCOLOR STYLE: Soft, muted color palette with translucent paint washes, watercolor texture bleeding at edges, "
        "flowing organic shapes, wet-on-wet effects, artistic splashes. Use secondary color undertones and gradual color transitions. "
        "Preserve exact facial identity while rendering with impressionistic watercolor techniques—soft, flowing, atmospheric."
    ),
    "pixel_art": (
        "PIXEL ART STYLE: Crisp pixelated edges, retro 8-bit or 16-bit appearance with limited discrete color palette (16-32 colors), "
        "blocky geometric shapes, no anti-aliasing, grid-based pixel placement. Maintain recognizable facial identity proportions "
        "but express them through pixel-perfect blocky mosaic technique with sharp color boundaries."
    ),
    "sticker": (
        "STICKER STYLE: Bold outlines with thick stroke borders (3-4px), flat solid colors with minimal shading, clean die-cut appearance, "
        "slightly exaggerated proportions suitable for sticker cutting. Strong color contrast, no gradients, simple shapes. "
        "Preserve exact facial identity but render with sticker-ready boldness and flat color simplicity."
    )
}

# Advanced structural engineering prompt focused heavily on facial mapping precision
IDENTITY_EXTRACTION_PROMPT = (
    "Analyze this child portrait photo with ABSOLUTE PRECISION and provide EXACT structural description of the face for avatar generation.\n"
    "Output EXACTLY these 5 critical sentences (one per field, no more, no less):\n"
    "1. PHYSICAL FACE STRUCTURE & TONE: Exact face shape, precise skin tone/undertone, age appearance.\n"
    "2. INDIVIDUAL FACIAL BIOMETRIC POINTS: Eye shape, pupil color, eyebrow thickness/alignment, nose/lip exact scale and proportions.\n"
    "3. HAIR VISIBILITY: State explicitly IF hair is visible in photo. If NO visible hair (bald, very short, or not shown), write 'NO_HAIR'. If hair IS visible, describe exact length, texture pattern, color, parting, and framing.\n"
    "4. CHARACTERISTIC MICRO-DETAILS: Any defining features like dimples, moles, birthmarks, ear positioning, or distinctive natural lines.\n"
    "5. EXACT FACE PROPORTIONS: Describe the exact positioning and proportions of eyes from center, forehead height ratio, cheekbone prominence, chin definition.\n"
    "Output ONLY these 5 sentences. Be extremely specific and measurable. Do NOT describe hair if it's not visible in the source photo."
)

# =====================================================================
# 2. CLIENT INITIALIZATION
# =====================================================================
client = OpenAI(api_key=settings.OPENAI_API_KEY)

# =====================================================================
# 3. SERVICE EXECUTABLE FUNCTIONS
# =====================================================================

async def extract_visual_identity_map(file_bytes: bytes, mime_type: str) -> tuple:
    """
    Analyzes the uploaded photo using the vision model to extract an enhanced 
    high-accuracy architectural blueprint of the individual's core structural facial features.
    Returns: (identity_details, has_hair_visible)
    """
    loop = asyncio.get_running_loop()
    file_id = None
    file_stream = BytesIO(file_bytes)
    file_stream.name = "vision_input.png"

    try:
        file_upload = await loop.run_in_executor(
            None,
            lambda: client.files.create(
                file=file_stream,
                purpose="vision"
            )
        )
        file_id = getattr(file_upload, "id", None)

        if not file_id:
            raise Exception("Vision file upload failed to return a valid file ID.")

        response = await loop.run_in_executor(
            None,
            lambda: client.responses.create(
                model=settings.TEXT_VISION_MODEL,
                input=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "input_text", "text": IDENTITY_EXTRACTION_PROMPT},
                            {
                                "type": "input_image",
                                "detail": "high",
                                "file_id": file_id
                            }
                        ]
                    }
                ]
            )
        )

        visual_map = getattr(response, "output_text", "").strip()
        if visual_map:
            has_hair = "NO_HAIR" not in visual_map.upper()
            print(f"✨ High-Precision Face Identity Map Successfully Extracted:\n{visual_map}\n")
            print(f"📍 Hair Visible: {has_hair}\n")
            return visual_map, has_hair

    except Exception as e:
        print(f"⚠️ Identity mapping fallback activated: {str(e)}")

    finally:
        if file_id:
            try:
                await loop.run_in_executor(
                    None,
                    lambda: client.files.delete(file_id)
                )
            except Exception as cleanup_error:
                print(f"⚠️ Failed cleaning temporary vision file: {cleanup_error}")

    return "A child's face with natural facial features, soft round cheeks.", True


async def generate_single_state_worker(emotion: str, instruction: str, identity_details: str, child_id: str, avatar_type: str = "cartoon", has_hair: bool = True) -> tuple:
    """
    Worker task that handles generating a single avatar state.
    Designed to run concurrently in parallel execution batches.
    Adapts prompt based on whether hair is visible in source photo.
    """
    style_instruction = AVATAR_STYLE_MODIFIERS.get(avatar_type, AVATAR_STYLE_MODIFIERS["cartoon"])
    
    hair_instruction = (
        "Include hair exactly as described in the identity blueprint."
        if has_hair
        else "DO NOT render any hair. Focus exclusively on the face features only. No hair visible."
    )
    
    master_rendering_prompt = (
        f"ABSOLUTE CRITICAL REQUIREMENT FOR FACE IDENTITY MATCHING:\n"
        f"Generate a mood-based icon avatar where the face looks IDENTICALLY RECOGNIZABLE to source photo.\n"
        f"The facial identity is THE MOST IMPORTANT REQUIREMENT—it must match perfectly across all styles.\n\n"
        f"SOURCE IDENTITY BLUEPRINT (REPLICATE EXACTLY):\n{identity_details}\n\n"
        f"HAIR RENDERING: {hair_instruction}\n\n"
        f"STYLE SPECIFICATION:\n{style_instruction}\n\n"
        f"EMOTION REQUIREMENT: {instruction}\n\n"
        f"RENDERING RULES:\n"
        f"- Render ONLY face (and hair if visible in source, otherwise face only)\n"
        f"- Absolutely NO neck, shoulders, body, clothing, or background\n"
        f"- Circular portrait centered on light neutral background\n"
        f"- Professional mood-icon style for app use\n"
        f"- No text, logos, or watermark overlays\n\n"
        f"PRIORITY (DO NOT COMPROMISE):\n"
        f"1. FACE IDENTITY ACCURACY - Must be instantly recognizable as the same person\n"
        f"2. Style distinctiveness - Unique look for cartoon/watercolor/pixel_art/sticker\n"
        f"3. Emotion expression - Clear mood representation"
    )
    cache_key = f"{child_id}:{emotion}:{avatar_type}"
    
    try:
        print(f" Firing parallel pipeline request for state: [{emotion.upper()}] in {avatar_type} style")
        image_bytes = await execute_gpt_image_call(settings.PRIMARY_MODEL, master_rendering_prompt, child_id, emotion, avatar_type, quality_tier="low")
        return emotion, image_bytes
    except Exception as primary_error:
        print(f"Primary model failed for [{emotion}], hitting fallback. Error: {str(primary_error)}")
        try:
            image_bytes = await execute_gpt_image_call(settings.SECONDARY_MODEL, master_rendering_prompt, child_id, emotion, avatar_type, quality_tier="low")
            return emotion, image_bytes
        except Exception as fallback_error:
            print(f" Critical System Failure for state [{emotion}]: {str(fallback_error)}")
            return emotion, None


async def generate_all_states_avatars(child_id: str, file_bytes: bytes, mime_type: str, daycare_id: str = None, avatar_type: str = "cartoon") -> dict:
    """
    Extracts identity once (including hair visibility), then orchestrates parallel task pools to process
    all 6 required high-matching emotion states simultaneously for low latency response times.
    Generates avatars in the specified style (cartoon, watercolor, pixel_art, or sticker).
    Adapts rendering based on whether hair is visible in source photo.
    """
    # Step 1: Parse the comprehensive facial blueprint and detect hair visibility
    identity_details, has_hair = await extract_visual_identity_map(file_bytes, mime_type)
    
    # Step 2: Create concurrent coroutine tasks for your 6 required states
    tasks = [
        generate_single_state_worker(emotion, instruction, identity_details, child_id, avatar_type, has_hair)
        for emotion, instruction in EMOTION_MODIFIERS.items()
    ]
    
    # Step 3: Execute all 6 tasks in parallel simultaneously
    print(f" Launching parallel task worker pool for 6 required states in {avatar_type} style...")
    results = await asyncio.gather(*tasks)
    
    # Step 4: Map the parallel results back into a clean dictionary
    generated_assets = {emotion: path for emotion, path in results}
    return generated_assets


async def execute_gpt_image_call(model_name: str, prompt_text: str, child_id: str, emotion: str, avatar_type: str, quality_tier: str) -> bytes:
    """
    Executes the downstream rendering query running blocking requests inside
    an async loop executor to prevent performance degradation.
    """
    loop = asyncio.get_running_loop()
    
    try:
        response = await loop.run_in_executor(
            None,
            lambda: client.images.generate(
                model=model_name,
                prompt=prompt_text,
                n=1,
                size=AVATAR_SIZE,
                output_format="png",
                extra_body={
                    "quality": quality_tier
                }
            )
        )

        image_bytes = None
        if response.data:
            item = response.data[0]
            image_b64 = getattr(item, "b64_json", None)
            image_url = getattr(item, "url", None)

            if image_b64:
                image_bytes = base64.b64decode(image_b64)
            elif image_url:
                def download_image() -> bytes:
                    resp = httpx.get(image_url, timeout=20.0)
                    resp.raise_for_status()
                    return resp.content

                image_bytes = await loop.run_in_executor(
                    None,
                    download_image
                )

        if not image_bytes:
            raise Exception("Image generation failed without returning a valid asset.")

        print(f" Success! [{avatar_type.upper()}] [{emotion.upper()}] avatar generated in memory")
        return image_bytes
            
    except Exception as e:
        print(f"Error during OpenAI image generation call: {str(e)}")
        raise e
        
    raise Exception("Image generation failed without returning a valid asset.")