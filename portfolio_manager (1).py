import os
from datetime import datetime


class PortfolioManager:
    """
    Handles saving uploaded evidence images to a local folder structure.

    Storage layout:
        student_evidence/
            <student_id>/
                evidence_<timestamp>.<ext>
    """

    def __init__(self, storage_dir: str = "student_evidence"):
        self.storage_dir = storage_dir
        os.makedirs(self.storage_dir, exist_ok=True)

    def save_evidence(self, student_id: str, uploaded_file) -> str:
        """
        Saves a Streamlit UploadedFile to disk and returns the file path.

        Args:
            student_id:    The student's unique ID string.
            uploaded_file: A Streamlit UploadedFile object.

        Returns:
            The absolute (or relative) path to the saved file.
        """
        student_dir = os.path.join(self.storage_dir, str(student_id))
        os.makedirs(student_dir, exist_ok=True)

        ext = uploaded_file.name.rsplit(".", 1)[-1].lower()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"evidence_{timestamp}.{ext}"
        full_path = os.path.join(student_dir, filename)

        with open(full_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        return full_path

    def list_evidence(self, student_id: str) -> list[str]:
        """Returns a list of file paths for a given student."""
        student_dir = os.path.join(self.storage_dir, str(student_id))
        if not os.path.exists(student_dir):
            return []
        return [
            os.path.join(student_dir, f)
            for f in sorted(os.listdir(student_dir))
            if f.startswith("evidence_")
        ]

    def delete_evidence(self, file_path: str) -> bool:
        """Deletes a file from disk. Returns True on success."""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                return True
        except OSError:
            pass
        return False
