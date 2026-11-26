import os

def extract_text_from_file(file_path):
    """
    Extracts plain text from a saved PDF or TXT file.
    Uses pypdf / PyPDF2 if available, or basic stream decode.
    """
    if not os.path.exists(file_path):
        return ""

    ext = file_path.rsplit(".", 1)[-1].lower()
    if ext == "txt":
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
        except Exception:
            return ""

    if ext == "pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            text = []
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text.append(extracted)
            return "\n".join(text)
        except Exception:
            pass

        try:
            import PyPDF2
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                text = []
                for page in reader.pages:
                    extracted = page.extract_text()
                    if extracted:
                        text.append(extracted)
                return "\n".join(text)
        except Exception as e:
            print(f"PDF extraction error: {e}")
            return ""

    return ""
