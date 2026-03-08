import json
import os
import uuid
from dataclasses import dataclass, asdict, field
from typing import List, Optional, Dict, Any
from datetime import datetime

class TodoError(Exception):
    """Base exception for the Todo application."""
    pass

class TaskNotFoundError(TodoError):
    """Raised when a task cannot be found in the registry."""
    pass

@dataclass
class TodoItem:
    """
    Represents a single task in the todo list.

    Attributes:
        id (str): Unique identifier for the task.
        title (str): The description of the task.
        completed (bool): Status of the task completion.
        created_at (str): ISO formatted timestamp of creation.
    """
    title: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    completed: bool = False
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts the dataclass instance to a dictionary.

        Returns:
            Dict[str, Any]: Dictionary representation of the task.
        """
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TodoItem":
        """
        Creates a TodoItem instance from a dictionary.

        Args:
            data (Dict[str, Any]): Dictionary containing task data.

        Returns:
            TodoItem: A new instance of TodoItem.
        """
        return cls(**data)

class TodoManager:
    """
    Manages the lifecycle and persistence of Todo items.
    """

    def __init__(self, storage_file: str = "todos.json") -> None:
        """
        Initializes the manager with a storage path.

        Args:
            storage_file (str): Path to the JSON file for persistence.
        """
        self.storage_file: str = storage_file
        self.tasks: Dict[str, TodoItem] = self._load_tasks()

    def _load_tasks(self) -> Dict[str, TodoItem]:
        """
        Loads tasks from the local JSON file.

        Returns:
            Dict[str, TodoItem]: A mapping of task IDs to TodoItem objects.
        """
        if not os.path.exists(self.storage_file):
            return {}
        
        try:
            with open(self.storage_file, "r") as f:
                data: List[Dict[str, Any]] = json.load(f)
                return {item["id"]: TodoItem.from_dict(item) for item in data}
        except (json.JSONDecodeError, IOError, KeyError):
            return {}

    def _save_tasks(self) -> None:
        """
        Persists the current tasks to the JSON file.

        Raises:
            IOError: If the file cannot be written.
        """
        try:
            with open(self.storage_file, "w") as f:
                json.dump([task.to_dict() for task in self.tasks.values()], f, indent=4)
        except IOError as e:
            raise TodoError(f"Failed to save tasks: {e}")

    def add_task(self, title: str) -> TodoItem:
        """
        Creates and stores a new task.

        Args:
            title (str): The title/description of the task.

        Returns:
            TodoItem: The newly created task object.

        Raises:
            ValueError: If the title is empty.
        """
        if not title.strip():
            raise ValueError("Task title cannot be empty.")
        
        new_task = TodoItem(title=title.strip())
        self.tasks[new_task.id] = new_task
        self._save_tasks()
        return new_task

    def list_tasks(self, include_completed: bool = True) -> List[TodoItem]:
        """
        Retrieves all tasks, optionally filtering by completion status.

        Args:
            include_completed (bool): Whether to include tasks marked as done.

        Returns:
            List[TodoItem]: A list of task objects.
        """
        if include_completed:
            return list(self.tasks.values())
        return [t for t in self.tasks.values() if not t.completed]

    def complete_task(self, task_id: str) -> TodoItem:
        """
        Marks a specific task as completed.

        Args:
            task_id (str): The unique ID of the task.

        Returns:
            TodoItem: The updated task object.

        Raises:
            TaskNotFoundError: If the ID does not exist.
        """
        if task_id not in self.tasks:
            raise TaskNotFoundError(f"Task with ID {task_id} not found.")
        
        self.tasks[task_id].completed = True
        self._save_tasks()
        return self.tasks[task_id]

    def delete_task(self, task_id: str) -> bool:
        """
        Removes a task from the registry.

        Args:
            task_id (str): The unique ID of the task.

        Returns:
            bool: True if deletion was successful.

        Raises:
            TaskNotFoundError: If the ID does not exist.
        """
        if task_id not in self.tasks:
            raise TaskNotFoundError(f"Task with ID {task_id} not found.")
        
        del self.tasks[task_id]
        self._save_tasks()
        return True

def main() -> None:
    """
    Entry point for the Todo Application CLI.
    """
    manager = TodoManager()
    
    print("--- Production Todo Manager ---")
    
    # Example Usage
    try:
        # Adding a task
        task = manager.add_task("Review pull requests")
        print(f"Added: {task.title} (ID: {task.id})")
        
        # Listing tasks
        print("\nCurrent Tasks:")
        for t in manager.list_tasks():
            status = "[X]" if t.completed else "[ ]"
            print(f"{status} {t.id[:8]}... {t.title}")
            
        # Completing a task
        manager.complete_task(task.id)
        print(f"\nTask {task.id[:8]} marked as complete.")
        
    except TodoError as e:
        print(f"Error: {e}")
    except Exception as e:
        print(f"Unexpected error: {e}")

if __name__ == "__main__":
    main()