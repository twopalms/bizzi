import io

import magic
from django.core.files import File
from django.core.files.uploadedfile import SimpleUploadedFile, UploadedFile
from django.http.request import HttpRequest
from PIL import Image


def get_mimetype(file: File) -> str:
    file.seek(0)
    file_header = file.read(2048)
    file.seek(0)

    return magic.from_buffer(file_header, mime=True)


def convert_to_webp(uploaded_file: UploadedFile, quality: int = 85) -> UploadedFile:
    """
    Convert an UploadedFile to WebP format and return a new UploadedFile.

    Args:
        uploaded_file: The original uploaded image file
        quality: WebP quality (0-100, default 85)

    Returns:
        New UploadedFile containing the WebP converted image

    Raises:
        ValueError: If the file cannot be processed as an image
    """
    try:
        # Open the image
        uploaded_file.seek(0)
        image = Image.open(uploaded_file)

        # Convert to RGB if necessary (WebP doesn't support all modes)
        if image.mode in ("RGBA", "LA", "P"):
            # Keep transparency for RGBA
            if image.mode == "RGBA":
                pass  # WebP supports RGBA
            else:
                image = image.convert("RGB")

        elif image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGB")

        output = io.BytesIO()

        image.save(output, format="WebP", quality=quality, optimize=True)
        output.seek(0)

        # Generate new filename
        original_name = uploaded_file.name or "image"
        base_name = original_name.rsplit(".", 1)[0] if "." in original_name else original_name
        new_name = f"{base_name}.webp"

        # Create new UploadedFile
        return SimpleUploadedFile(
            content=output.getvalue(), name=new_name, content_type="image/webp"
        )

    except Exception as e:
        raise ValueError(f"Failed to convert image to WebP: {str(e)}")
    finally:
        # Reset original file position
        uploaded_file.seek(0)


def get_file_size(
    file: UploadedFile, request: HttpRequest, max_size: int = 10 * 1024 * 1024
) -> int:
    """
    Return the file size in bytes. If the file is larger than max_size, the file size
    will not be read.
    """
    # Check file size using multiple methods
    file_size = None

    # Method 1: Use file.size if available
    if hasattr(file, "size") and file.size is not None:
        file_size = file.size

    # Method 2: Try content-length header
    elif hasattr(request, "META") and "CONTENT_LENGTH" in request.META:
        try:
            file_size = int(request.META["CONTENT_LENGTH"])
        except (ValueError, TypeError):
            pass

    # Method 3: Read chunks to determine size (fallback)
    if file_size is None:
        file.seek(0)
        total_read = 0
        chunk_size = 8192  # 8KB chunks

        while True:
            chunk = file.read(chunk_size)
            if not chunk:
                break
            total_read += len(chunk)

            # Stop reading if we exceed max_size
            if total_read > max_size:
                raise ValueError(f"File too large. Maximum size is {max_size} bytes.")

        file_size = total_read
        file.seek(0)

    return file_size
