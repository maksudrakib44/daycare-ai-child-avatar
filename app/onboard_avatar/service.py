import asyncio
import base64
from io import BytesIO

import httpx
from openai import OpenAI
from config import settings

# =====================================================================
# 1. SYSTEM-WIDE CONSTANTS & TOP 6 HIGH-ACCURACY EMOTION MODIFIERS
# =====================================================================
# Keep a supported minimum resolution for this model while preserving identity and expression.
AVATAR_SIZE = "1024x1024"

# Generate the four key emotion states for speed and usability.
EMOTION_MODIFIERS = {
    "happy": "The face must have a joyful, big radiant open-mouthed smile, with bright sparkling eyes reflecting absolute happiness.",
    "sad": "The face must have a distinct crying or sad pout expression, down-turned sad eyes, with soft cartoon tears or a sad mouth.",
    "surprised": "The face must have wide round open eyes, highly arched raised eyebrows, and a small round gasping open mouth 'O' shape of astonishment.",
    "angry": "The face must have lowered knit eyebrows forming a determined scowl, with slightly puffed cheeks and a tight mouth showing frustration."
}

# Avatar type style modifiers - HIGHLY DISTINCTIVE and unique rendering specifications
AVATAR_STYLE_MODIFIERS = {
    "cartoon": (
        "CARTOON STYLE (IDENTITY-PRESERVING): Keep the drawing light and natural, not exaggerated. Preserve the exact same child identity across all emotions: same face shape, same skin tone, same eye color, same eyebrow shape, same nose and mouth structure, same hair length, same hair color, same hair texture, same hair parting, same hairline, and same visible marks. Only the expression should change."
    ),
    "watercolor": (
        "WATERCOLOR STYLE (IDENTITY-PRESERVING): Use soft watercolor texture while preserving the exact same child identity across all emotions. Keep the facial proportions, age, hair shape, hair color, and visible features consistent with the source photo. Only the expression should change."
    ),
    "pixel_art": (
        "PIXEL ART STYLE (IDENTITY-PRESERVING): Preserve the exact same child identity across all emotions in a limited-palette pixel style. Keep the same face proportions, age appearance, hair length, hair color, hair curl pattern, and visible marks as the source. Only the emotion should change."
    ),
    "sticker": (
        "STICKER STYLE (IDENTITY-PRESERVING): Keep the sticker clean and simple, but preserve the same child identity in every version. Maintain the same face shape, skin tone, age look, hair type, hair color, hair size, and unique details. Only the emotional expression should differ."
    )
}

# Advanced structural engineering prompt focused heavily on facial mapping precision
IDENTITY_EXTRACTION_PROMPT = (
    "Analyze this child portrait photo with ABSOLUTE PRECISION and provide an EXACT structural description of the face for avatar generation.\n"
    "Important rules: Do NOT invent features, do NOT add or assume dimples/freckles/marks unless clearly visible, and DO preserve the child's apparent age exactly.\n"
    "Output EXACTLY these 5 critical sentences (one per field, no more, no less):\n"
    "1. PHYSICAL FACE STRUCTURE & TONE: Exact face shape, precise skin tone/undertone, apparent age range, jawline, cheek fullness, and overall facial silhouette.\n"
    "2. INDIVIDUAL FACIAL BIOMETRIC POINTS: Eye shape, eye color, pupil size, eyebrow shape/thickness/alignment, nose shape/bridge/width, lip shape/fullness, and exact facial proportions.\n"
    "3. HAIR VISIBILITY: State explicitly IF hair is visible in photo. If NO visible hair write 'NO_HAIR'. If hair IS visible, describe exact length, texture (straight/wavy/curly), curl tightness, color, parting, hairline, and precise face-framing behavior.\n"
        "3. HAIR VISIBILITY: State explicitly IF hair is visible in photo. If NO visible hair write 'NO_HAIR'. If hair IS visible, describe exact length (short/medium/long or approximate cm), texture (straight/wavy/curly), curl tightness (loose/wavy/tight), color, parting, hairline, and precise face-framing behavior.\n"
    "4. CHARACTERISTIC MICRO-DETAILS: Only list visible defining features (dimples, moles, freckles, scars, birthmarks). If none are visible, write 'NO_DISTINCTIVE_MARKS'. Avoid guessing.\n"
    "5. EXACT FACE PROPORTIONS: Describe eye spacing from center, forehead-to-face ratio, cheekbone prominence, nose-to-mouth distance, chin definition, and face width with precise relative measures.\n"
    "Output ONLY these 5 sentences. Be extremely specific, measurable, and unique to this child."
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


async def generate_single_state_worker(
    emotion: str,
    instruction: str,
    identity_details: str,
    avatar_type: str = "cartoon",
    has_hair: bool = True,
    source_image_bytes: bytes | None = None,
    mime_type: str = "image/png",
) -> tuple:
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
        f"Generate a mood-based icon avatar where the face is instantly recognizable as the exact same child from the provided source photo in every emotion variant.\n"
        f"Use the source photo as a strict identity reference. The base identity must remain constant across all expressions: same face shape, same skin tone, same eyes, same eyebrows, same nose, same lips, same age appearance, same hair size, same hair color, same hair type, same curl pattern, same hairline, and same visible distinctive features.\n"
        f"Only the facial expression should change. Do NOT invent or alter features, proportions, age, gender, or identity.\n"
        f"The facial identity is THE HIGHEST PRIORITY—do not let style or emotion override the child’s recognizable identity.\n\n"
        f"SOURCE IDENTITY BLUEPRINT (REPLICATE EXACTLY):\n{identity_details}\n\n"
        f"MANDATORY IDENTITY MATCH RULES (READ CAREFULLY):\n"
        f"- Preserve the child’s apparent age exactly; do NOT make the child look older or younger.\n"
        f"- Preserve the same face shape, skin tone, hairline, eye shape, eye color, eyebrow shape, nose shape, lip shape, chin definition, and overall face look in every variant.\n"
        f"- Preserve only VISIBLE distinctive marks (dimples, moles, freckles). If the blueprint says 'NO_DISTINCTIVE_MARKS', do not add any.\n"
        f"- Keep proportions accurate; avoid stylizations that alter perceived identity or age.\n"
        f"- HAIR: If identity blueprint indicates 'NO_HAIR', render no hair. If hair is present, match length, volume, hairline, color, texture, curl type, parting, and face-framing behavior exactly.\n"
        f"- For every child, keep the result visually unique and distinct from other children; avoid generic or interchangeable faces.\n\n"
        f"HAIR RENDERING: {hair_instruction}\n\n"
        f"STYLE SPECIFICATION (light stylization only):\n{style_instruction}\n\n"
        f"EMOTION REQUIREMENT: {instruction}\n\n"
        f"RENDERING RULES:\n"
        f"- Render ONLY the head/face (and hair if visible). No neck, shoulders, clothing, or background elements.\n"
        f"- Use subtle stylistic treatments; avoid heavy exaggeration of features that would change identity or age.\n"
        f"- Do not invent marks, accessories, or clothing; do not add text or logos.\n"
        f"- Ensure color choices do not alter apparent skin tone or hair color.\n"
        f"- Keep each child’s face visually distinct and recognizable as an individual identity.\n\n"
        f"PRIORITY (DO NOT COMPROMISE):\n"
        f"1. FACE IDENTITY ACCURACY\n"
        f"2. Preserve apparent age and unique identity details\n"
        f"3. Gentle style fidelity\n"
        f"4. Clear emotion expression"
    )
    cache_key = f"{emotion}:{avatar_type}"
    
    try:
        print(f" Firing parallel pipeline request for state: [{emotion.upper()}] in {avatar_type} style")
        image_bytes = await execute_gpt_image_call(
            settings.PRIMARY_MODEL,
            master_rendering_prompt,
            emotion,
            avatar_type,
            quality_tier="low",
            source_image_bytes=source_image_bytes,
            mime_type=mime_type,
        )
        return emotion, image_bytes
    except Exception as primary_error:
        print(f"Primary model failed for [{emotion}], hitting fallback. Error: {str(primary_error)}")
        try:
            image_bytes = await execute_gpt_image_call(
                settings.SECONDARY_MODEL,
                master_rendering_prompt,
                emotion,
                avatar_type,
                quality_tier="low",
                source_image_bytes=source_image_bytes,
                mime_type=mime_type,
            )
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
        generate_single_state_worker(emotion, instruction, identity_details, avatar_type=avatar_type, has_hair=has_hair)
        for emotion, instruction in EMOTION_MODIFIERS.items()
    ]
    
    # Step 3: Execute all 6 tasks in parallel simultaneously
    print(f" Launching parallel task worker pool for 6 required states in {avatar_type} style...")
    results = await asyncio.gather(*tasks)
    
    # Step 4: Map the parallel results back into a clean dictionary
    generated_assets = {emotion: path for emotion, path in results}
    return generated_assets


async def execute_gpt_image_call(
    model_name: str,
    prompt_text: str,
    emotion: str,
    avatar_type: str,
    quality_tier: str,
    source_image_bytes: bytes | None = None,
    mime_type: str = "image/png",
) -> bytes:
    """
    Executes the downstream rendering query running blocking requests inside
    an async loop executor to prevent performance degradation.
    """
    loop = asyncio.get_running_loop()
    
    try:
        response = None
        if source_image_bytes:
            image_stream = BytesIO(source_image_bytes)
            image_stream.name = f"source_reference.{mime_type.split('/')[-1] or 'png'}"
            response = await loop.run_in_executor(
                None,
                lambda: client.images.edit(
                    model=model_name,
                    image=image_stream,
                    prompt=prompt_text,
                    n=1,
                    size=AVATAR_SIZE,
                    output_format="png",
                    quality=quality_tier,
                )
            )
        else:
            response = await loop.run_in_executor(
                None,
                lambda: client.images.generate(
                    model=model_name,
                    prompt=prompt_text,
                    n=1,
                    size=AVATAR_SIZE,
                    output_format="png",
                    quality=quality_tier,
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