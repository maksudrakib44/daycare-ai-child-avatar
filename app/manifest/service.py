import os

async def get_avatar_file_path_by_id(child_id: str) -> str:
    """
    Looks up the generated local file path for a child's avatar directly from disk.
    """
    output_directory = "generated_output"
    local_file_name = f"child_{child_id}_avatar.png"
    file_path = os.path.join(output_directory, local_file_name)
    
    # Verify that the file actually exists on the hard drive
    if os.path.exists(file_path):
        return file_path
        
    return ""