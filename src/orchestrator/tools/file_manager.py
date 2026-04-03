# src/orchestrator/tools/file_manager.py
import os

class FileManager:
    @staticmethod
    def write_file(filename: str, content: str, directory: str = "output"):
        path = os.path.join(directory, filename)
        # Create all parent directories for nested file paths
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return path

    @staticmethod
    def read_file(filepath: str):
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()