from __future__ import annotations

VIDEO_EXTENSIONS = {
    ".mp4",
    ".mkv",
    ".avi",
    ".mov",
    ".flv",
    ".wmv",
    ".m4v",
    ".ts",
}

IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".bmp",
    ".webp",
    ".tif",
    ".tiff",
}

DOCUMENT_EXTENSIONS = {
    ".pdf",
    ".doc",
    ".docx",
    ".txt",
    ".md",
    ".ppt",
    ".pptx",
    ".xls",
    ".xlsx",
}


def category_for_extension(ext: str) -> str:
    lower = ext.lower()
    if lower in VIDEO_EXTENSIONS:
        return "video"
    if lower in IMAGE_EXTENSIONS:
        return "image"
    if lower in DOCUMENT_EXTENSIONS:
        return "document"
    return "other"

