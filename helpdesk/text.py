"""Tiện ích xử lý văn bản tiếng Việt."""
import unicodedata


def strip_accents(text: str) -> str:
    """'Đào thế 1m5' -> 'dao the 1m5': bỏ dấu, chữ thường, để so khớp từ khoá."""
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFD", text)
    return "".join(c for c in text if unicodedata.category(c) != "Mn").lower()
