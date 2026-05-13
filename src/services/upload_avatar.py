"""
Cloudinary upload service module.

Provides avatar image upload functionality via the Cloudinary API.
"""

import cloudinary
import cloudinary.uploader

from src.conf.config import settings

class UploadService:
    """
    Static service for uploading images to Cloudinary.

    Cloudinary credentials are configured at class definition time.
    """
    cloudinary.config(
        cloud_name=settings.CLOUDINARY_NAME,
        api_key=settings.CLOUDINARY_API_KEY,
        api_secret=settings.CLOUDINARY_API_SECRET,
        secure=True,
    )

    @staticmethod
    def upload_image(file, public_id: str) -> str:
        """
        Upload an image to Cloudinary and return a transformed URL.

        The image is cropped to 250×250 pixels (fill mode).

        :param file: File-like object to upload.
        :param public_id: Cloudinary public ID for the image.
        :returns: The URL of the uploaded and transformed image.
        """
        r = cloudinary.uploader.upload(file, public_id=public_id, overwrite=True)
        return cloudinary.CloudinaryImage(public_id).build_url(
            width=250, height=250, crop="fill", version=r.get("version")
        )
