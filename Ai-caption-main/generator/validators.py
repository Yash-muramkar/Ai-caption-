from django.core.exceptions import ValidationError


MAX_UPLOAD_SIZE = 25 * 1024 * 1024
ALLOWED_CONTENT_PREFIXES = ("image/", "video/")
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov", ".avi", ".mkv"}


def clean_text(value, max_length=500, default=""):
    value = (value or default).strip()
    if len(value) > max_length:
        raise ValidationError(f"Value must be {max_length} characters or fewer.")
    return value


def validate_upload(file_obj):
    if not file_obj:
        raise ValidationError("A media file is required.")

    content_type = getattr(file_obj, "content_type", "") or ""
    if not content_type.startswith(ALLOWED_CONTENT_PREFIXES):
        raise ValidationError("Only image and video uploads are supported.")

    if file_obj.size > MAX_UPLOAD_SIZE:
        raise ValidationError("Upload must be 25 MB or smaller.")

    filename = (file_obj.name or "").lower()
    if "." not in filename or "." + filename.rsplit(".", 1)[-1] not in ALLOWED_EXTENSIONS:
        raise ValidationError("Unsupported file extension.")

    return file_obj
