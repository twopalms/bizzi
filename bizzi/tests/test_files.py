import io
from unittest.mock import Mock

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http.request import HttpRequest
from PIL import Image

from bizzi.files import convert_to_webp, get_file_size, get_mimetype


class TestGetMimetype:
    def test_get_mimetype_jpeg(self):
        # Create a minimal JPEG file
        jpeg_data = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x01\x00H\x00H\x00\x00\xff\xdb"
        file = SimpleUploadedFile("test.jpg", jpeg_data, content_type="image/jpeg")

        mimetype = get_mimetype(file)
        assert mimetype == "image/jpeg"

    def test_get_mimetype_png(self):
        # Create a minimal PNG file
        png_data = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
        file = SimpleUploadedFile("test.png", png_data, content_type="image/png")

        mimetype = get_mimetype(file)
        assert mimetype == "image/png"

    def test_get_mimetype_webp(self):
        # Create a minimal WebP file
        webp_data = b"RIFF\x1a\x00\x00\x00WEBPVP8 \x0e\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00"
        file = SimpleUploadedFile("test.webp", webp_data, content_type="image/webp")

        mimetype = get_mimetype(file)
        assert mimetype == "image/webp"

    def test_get_mimetype_text_file(self):
        file = SimpleUploadedFile("test.txt", b"Hello world", content_type="text/plain")

        mimetype = get_mimetype(file)
        assert mimetype == "text/plain"

    def test_get_mimetype_resets_file_position(self):
        file = SimpleUploadedFile("test.txt", b"Hello world", content_type="text/plain")
        file.seek(5)  # Move position

        get_mimetype(file)

        # File position should be reset to 0
        assert file.tell() == 0


class TestConvertToWebp:
    def test_convert_jpeg_to_webp(self):
        # Create a simple JPEG image
        img = Image.new("RGB", (100, 100), color="red")
        jpeg_buffer = io.BytesIO()
        img.save(jpeg_buffer, format="JPEG")
        jpeg_buffer.seek(0)

        uploaded_file = SimpleUploadedFile(
            "test.jpg", jpeg_buffer.getvalue(), content_type="image/jpeg"
        )

        webp_file = convert_to_webp(uploaded_file)

        assert webp_file.name == "test.webp"
        assert webp_file.content_type == "image/webp"
        assert webp_file.size > 0  # pyright: ignore

        # Verify the converted file is actually WebP
        webp_file.seek(0)
        converted_img = Image.open(webp_file)
        assert converted_img.format == "WEBP"
        assert converted_img.size == (100, 100)

    def test_convert_png_with_transparency_to_webp(self):
        # Create a PNG with transparency
        img = Image.new("RGBA", (100, 100), color=(255, 0, 0, 128))
        png_buffer = io.BytesIO()
        img.save(png_buffer, format="PNG")
        png_buffer.seek(0)

        uploaded_file = SimpleUploadedFile(
            "test.png", png_buffer.getvalue(), content_type="image/png"
        )

        webp_file = convert_to_webp(uploaded_file)

        assert webp_file.name == "test.webp"
        assert webp_file.content_type == "image/webp"

        # Verify transparency is preserved
        webp_file.seek(0)
        converted_img = Image.open(webp_file)
        assert converted_img.format == "WEBP"
        assert converted_img.mode == "RGBA"

    def test_convert_with_custom_quality(self):
        img = Image.new("RGB", (100, 100), color="blue")
        jpeg_buffer = io.BytesIO()
        img.save(jpeg_buffer, format="JPEG")
        jpeg_buffer.seek(0)

        uploaded_file = SimpleUploadedFile(
            "test.jpg", jpeg_buffer.getvalue(), content_type="image/jpeg"
        )

        webp_file = convert_to_webp(uploaded_file, quality=50)

        assert webp_file.content_type == "image/webp"
        assert webp_file.size > 0  # pyright: ignore

    def test_convert_filename_without_extension(self):
        img = Image.new("RGB", (10, 10), color="green")
        jpeg_buffer = io.BytesIO()
        img.save(jpeg_buffer, format="JPEG")
        jpeg_buffer.seek(0)

        uploaded_file = SimpleUploadedFile(
            "noextension", jpeg_buffer.getvalue(), content_type="image/jpeg"
        )

        webp_file = convert_to_webp(uploaded_file)

        assert webp_file.name == "noextension.webp"

    def test_convert_invalid_image_raises_error(self):
        invalid_file = SimpleUploadedFile("test.txt", b"not an image", content_type="text/plain")

        with pytest.raises(ValueError, match="Failed to convert image to WebP"):
            convert_to_webp(invalid_file)

    def test_resets_original_file_position(self):
        img = Image.new("RGB", (10, 10), color="yellow")
        jpeg_buffer = io.BytesIO()
        img.save(jpeg_buffer, format="JPEG")
        jpeg_buffer.seek(0)

        uploaded_file = SimpleUploadedFile(
            "test.jpg", jpeg_buffer.getvalue(), content_type="image/jpeg"
        )
        uploaded_file.seek(100)  # Move position

        convert_to_webp(uploaded_file)

        # Original file position should be reset
        assert uploaded_file.tell() == 0


class TestGetFileSize:
    def test_get_file_size_from_file_attribute(self):
        file = SimpleUploadedFile("test.txt", b"Hello world", content_type="text/plain")
        request = Mock(spec=HttpRequest)

        size = get_file_size(file, request)

        assert size == 11  # len("Hello world")

    def test_get_file_size_from_content_length_header(self):
        file = Mock()
        file.size = None

        request = Mock()
        request.META = {"CONTENT_LENGTH": "1024"}

        size = get_file_size(file, request)

        assert size == 1024

    def test_get_file_size_invalid_content_length_falls_back_to_reading(self):
        file_data = b"test data"
        file = SimpleUploadedFile("test.txt", file_data, content_type="text/plain")
        file.size = None  # Force fallback

        request = Mock()
        request.META = {"CONTENT_LENGTH": "invalid"}

        size = get_file_size(file, request)

        assert size == len(file_data)

    def test_get_file_size_chunked_reading(self):
        # Create a file larger than chunk size
        large_data = b"x" * 10000
        file = SimpleUploadedFile("large.txt", large_data, content_type="text/plain")
        file.size = None  # Force chunked reading

        request = Mock()
        request.META = {}

        size = get_file_size(file, request)

        assert size == 10000

    def test_get_file_size_exceeds_max_size_raises_validation_error(self):
        large_data = b"x" * 1000
        file = SimpleUploadedFile("large.txt", large_data, content_type="text/plain")
        file.size = None  # Force chunked reading

        request = Mock()
        request.META = {}

        with pytest.raises(ValueError, match="File too large"):
            get_file_size(file, request, max_size=500)  # Set lower max_size

    def test_get_file_size_resets_file_position(self):
        file = SimpleUploadedFile("test.txt", b"Hello world", content_type="text/plain")
        file.size = None  # Force chunked reading
        file.seek(5)  # Move position

        request = Mock()
        request.META = {}

        get_file_size(file, request)

        # File position should be reset to 0
        assert file.tell() == 0

    def test_get_file_size_empty_file(self):
        file = SimpleUploadedFile("empty.txt", b"", content_type="text/plain")
        request = Mock(spec=HttpRequest)

        size = get_file_size(file, request)

        assert size == 0
