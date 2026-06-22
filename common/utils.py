import os
import uuid

def upload_to_path(instance, filename):
    """
    Generate a unique file path for uploaded files to prevent name conflicts.
    Files are saved in a subfolder named after the lowercase class name (e.g., productimage, user).
    """
    ext = filename.split('.')[-1]
    new_filename = f"{uuid.uuid4().hex}.{ext}"
    folder_name = instance.__class__.__name__.lower()
    return os.path.join(f"{folder_name}s/", new_filename)
