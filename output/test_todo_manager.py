import pytest
import json
import os
from unittest.mock import patch, mock_open
from datetime import datetime
from todo_manager import TodoItem, TodoManager, TodoError, TaskNotFoundError

@pytest.fixture
def temp_storage(tmp_path):
    """Provides a temporary file path for storage."""
    return str(tmp_path / "test_todos.json")

@pytest.fixture
def manager(temp_storage):
    """Provides a TodoManager instance using a temporary file."""
    return TodoManager(storage_file=temp_storage)

class TestTodoItem:
    def test_todo_item_initialization(self):
        title = "Test Task"
        item = TodoItem(title=title)
        assert item.title == title
        assert isinstance(item.id, str)
        assert item.completed is False
        assert isinstance(item.created_at, str)
        # Verify ISO format
        assert datetime.fromisoformat(item.created_at)

    def test_to_dict(self):
        item = TodoItem(title="Dict Task")
        data = item.to_dict()
        assert data["title"] == item.title
        assert data["id"] == item.id
        assert data["completed"] == item.completed
        assert data["created_at"] == item.created_at

    def test_from_dict(self):
        data = {
            "title": "From Dict",
            "id": "123",
            "completed": True,
            "created_at": datetime.now().isoformat()
        }
        item = TodoItem.from_dict(data)
        assert item.title == data["title"]
        assert item.id == data["id"]
        assert item.completed == data["completed"]
        assert item.created_at == data["created_at"]

class TestTodoManager:
    def test_add_task_success(self, manager):
        title = "  Buy Milk  "
        task = manager.add_task(title)
        
        assert task.title == title.strip()
        assert task.id in manager.tasks
        assert len(manager.tasks) == 1
        
        # Verify persistence
        with open(manager.storage_file, "r") as f:
            data = json.load(f)
            assert len(data) == 1
            assert data[0]["title"] == title.strip()

    def test_add_task_empty_title(self, manager):
        with pytest.raises(ValueError, match="Task title cannot be empty."):
            manager.add_task("")
        
        with pytest.raises(ValueError, match="Task title cannot be empty."):
            manager.add_task("   ")

    def test_list_tasks_filtering(self, manager):
        t1 = manager.add_task("Task 1")
        t2 = manager.add_task("Task 2")
        manager.complete_task(t1.id)

        all_tasks = manager.list_tasks(include_completed=True)
        incomplete_tasks = manager.list_tasks(include_completed=False)

        assert len(all_tasks) == 2
        assert len(incomplete_tasks) == 1
        assert incomplete_tasks[0].id == t2.id

    def test_complete_task_success(self, manager):
        task = manager.add_task("Finish homework")
        updated_task = manager.complete_task(task.id)
        
        assert updated_task.completed is True
        assert manager.tasks[task.id].completed is True

    def test_complete_task_not_found(self, manager):
        with pytest.raises(TaskNotFoundError):
            manager.complete_task("non-existent-id")

    def test_delete_task_success(self, manager):
        task = manager.add_task("Delete me")
        initial_count = len(manager.tasks)
        
        result = manager.delete_task(task.id)
        
        assert result is True
        assert task.id not in manager.tasks
        assert len(manager.tasks) == initial_count - 1

    def test_delete_task_not_found(self, manager):
        with pytest.raises(TaskNotFoundError):
            manager.delete_task("invalid-id")

    def test_load_tasks_invalid_json(self, temp_storage):
        with open(temp_storage, "w") as f:
            f.write("invalid json content")
        
        # Should handle JSONDecodeError and return empty dict
        new_manager = TodoManager(storage_file=temp_storage)
        assert len(new_manager.tasks) == 0

    def test_load_tasks_missing_file(self, tmp_path):
        missing_file = str(tmp_path / "ghost.json")
        new_manager = TodoManager(storage_file=missing_file)
        assert len(new_manager.tasks) == 0

    def test_persistence_between_instances(self, temp_storage):
        manager1 = TodoManager(storage_file=temp_storage)
        task = manager1.add_task("Persistent Task")
        
        manager2 = TodoManager(storage_file=temp_storage)
        assert task.id in manager2.tasks
        assert manager2.tasks[task.id].title == "Persistent Task"

    def test_save_tasks_io_error(self, manager):
        # Mock open to raise IOError during save
        with patch("builtins.open", mock_open()) as mocked_file:
            mocked_file.side_effect = IOError("Disk full")
            with pytest.raises(TodoError, match="Failed to save tasks"):
                manager.add_task("This will fail to save")

    def test_load_tasks_key_error(self, temp_storage):
        # Create JSON that lacks required 'id' key for TodoItem.from_dict
        bad_data = [{"title": "Missing ID"}]
        with open(temp_storage, "w") as f:
            json.dump(bad_data, f)
            
        new_manager = TodoManager(storage_file=temp_storage)
        assert len(new_manager.tasks) == 0

    def test_list_tasks_empty(self, manager):
        assert manager.list_tasks() == []

    def test_complete_already_completed_task(self, manager):
        task = manager.add_task("Double complete")
        manager.complete_task(task.id)
        # Completing again should not raise error and keep it True
        updated = manager.complete_task(task.id)
        assert updated.completed is True
        assert len(manager.tasks) == 1
        assert manager.tasks[task.id].completed is True