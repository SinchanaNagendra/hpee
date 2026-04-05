# src/orchestrator/tools/file_manager.py
import os

class FileManager:
    @staticmethod
    def write_file(filename: str, content: str, directory: str = "output"):
        os.makedirs(directory, exist_ok=True)
        path = os.path.join(directory, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return path

    @staticmethod
    def read_file(filepath: str):
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()