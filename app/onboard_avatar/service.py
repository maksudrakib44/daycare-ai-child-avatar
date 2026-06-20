import base64
import os
from google import genai
from google.genai import types
from config import settings

# Initialize the Google GenAI Client cleanly using settings
client = genai.Client(api_key=settings.GEMINI_API_KEY)

async def extract_visual_identity_map(file_bytes: bytes, mime_type: str) -> str:
    """
    Analyzes the uploaded photo using the text vision model from settings to build an exact,
    highly restrained architectural blueprint of the child's real features.
    """
    structured_prompt = (
        "Analyze this photo with precision and provide a direct, highly accurate description for an animation model. "
        "Strictly write exactly one explicit sentence for each of these 4 points:\n"
        "1. INDIVIDUAL FACE & EXPRESSION: Specify the exact facial structure ratio (e.g., slender oval face, soft rounded jawline), "
        "the precise eye shape, eyebrow alignment, skin tone match, and identical mouth shape (e.g., tight close-mouthed smile, or slight grin showing baby teeth).\n"
        "2. EXACT CLOTHING & PATTERNS: The precise style, collar type, sleeve length, exact colors, and accurate placement of patterns "
        "(e.g., white V-neck t-shirt with a small square pocket on the left chest, or white crew-neck shirt with detailed small multi-colored floral embroidery).\n"
        "3. HAIR STYLE & SCALE: The exact length, precise texture, color, curl pattern tightness, and critically, the hair volume "
        "(e.g., short, cropped dark brown wavy hair that sits close to the scalp without excessive volume, or fine wispy blonde baby hair lying flat on the forehead).\n"
        "4. POSTURE, POSE & STATE: The exact angle of the head, the physical position of the torso/arms, how they are posing, and the precise background surface context.\n"
        "Output ONLY these 4 sentences combined as a single continuous descriptive paragraph without introducing generic adjectives."
    )
    
    try:
        # Dynamically uses the model defined in your configuration
        response = client.models.generate_content(
            model=settings.TEXT_VISION_MODEL,
            contents=[
                types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
                structured_prompt
            ]
        )
        if response and response.text:
            visual_map = response.text.strip()
            print(f" Visual Identity Map Successfully Extracted using {settings.TEXT_VISION_MODEL}:\n{visual_map}\n")
            return visual_map
    except Exception as e:
        print(f" Identity mapping fallback activated: {str(e)}")
    
    return "A happy child with natural facial features and a bright expression."


async def generate_immediate_avatar(child_id: str, daycare_id: str, file_bytes: bytes, mime_type: str) -> str:
    """
    Coordinates the avatar asset generation pipeline via native central config Imagen endpoints.
    """
    # 1. Parse individual features safely using the central text model configuration
    identity_details = await extract_visual_identity_map(file_bytes, mime_type)
    
    # 2. Build the master prompt utilizing the extracted spatial descriptions
    master_rendering_prompt = (
        f"A premium, high-fidelity 3D Pixar-style digital character animation portrait of a child. "
        f"The character avatar must perfectly inherit and closely replicate these exact individual features: {identity_details}. "
        "Crucially, capture the precise facial structure proportions, the identical hair volume scale, the exact dress patterns, and body posture naturally. "
        "Avoid over-exaggerating facial feature distortion or blowing hair into oversized shapes; keep it accurate and natural to the description. "
        "Render with clean cinematic studio lighting, premium authentic materials, and a soft neutral solid background. "
        "No text, logos, or watermark overlays."
    )

    try:
        print(f"Starting pipeline. Attempting image generation with primary model: {settings.PRIMARY_MODEL}")
        return await execute_imagen_call(settings.PRIMARY_MODEL, master_rendering_prompt, child_id)
            
    except Exception as primary_error:
        print(f"Primary model [{settings.PRIMARY_MODEL}] failed due to error: {str(primary_error)}")
        print(f"Initiating failover logic with secondary model: {settings.SECONDARY_MODEL}")
        
        try:
            return await execute_imagen_call(settings.SECONDARY_MODEL, master_rendering_prompt, child_id)
        except Exception as fallback_error:
            print(f"Critical System Exception: Both pipelines failed: {str(fallback_error)}")
            raise Exception(f"Avatar processing run failed. Details: {str(fallback_error)}")

# Helper function to execute the image generation call with the specified model and prompt
async def execute_imagen_call(model_name: str, prompt_text: str, child_id: str) -> str:
    """
    Safely executes the native image generation framework via client.models.generate_images.
    """
    result = client.models.generate_images(
        model=model_name,
        prompt=prompt_text,
        config=types.GenerateImagesConfig(
            number_of_images=1,
            output_mime_type="image/png",
            aspect_ratio="1:1"
        )
    )
    
    if result and result.generated_images:
        generated_image = result.generated_images[0]
        img_data = generated_image.image.image_bytes
        
        # Save output binary cleanly to the local disk target directory
        output_directory = "generated_output"
        os.makedirs(output_directory, exist_ok=True)
        
        local_file_name = f"child_{child_id}_avatar.png"
        local_file_path = os.path.join(output_directory, local_file_name)
        
        with open(local_file_path, "wb") as image_file:
            image_file.write(img_data)
            
        print(f" Success! High-identity avatar physically saved to: {os.path.abspath(local_file_path)}")
        return local_file_path
        
    raise Exception("No image bytes returned from GenAI Imagen platform response structures.")