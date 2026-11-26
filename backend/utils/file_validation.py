import os
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"pdf", "txt"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def validate_and_save_upload(file_storage, target_dir):
    """
    Validates file extension and size, saves it with a secure filename,
    and returns (saved_path, None) or (None, error_message).
    """
    if not file_storage or file_storage.filename == "":
        return None, "No file selected."

    if not allowed_file(file_storage.filename):
        return None, "Invalid file format. Only PDF and TXT resumes are supported."

    # Verify size
    file_storage.seek(0, os.SEEK_END)
    size = file_storage.tell()
    file_storage.seek(0)
    if size > MAX_FILE_SIZE:
        return None, f"File exceeds maximum allowed size of 5 MB ({size / (1024 * 1024):.2f} MB)."

    os.makedirs(target_dir, exist_ok=True)
    filename = secure_filename(file_storage.filename)
    unique_name = f"{os.urandom(6).hex()}_{filename}"
    save_path = os.path.join(target_dir, unique_name)
    file_storage.save(save_path)
    return save_path, None
