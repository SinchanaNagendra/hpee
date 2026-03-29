import pytest
from todo_app import TodoApp, TodoItem


@pytest.fixture
def app():
    """Provides a fresh TodoApp instance for each test."""
    return TodoApp()

def test_initial_state(app):
    """Tests that the TodoApp initializes correctly."""
    assert app.list_todos() == []
    assert app._next_id == 1

def test_add_todo(app):
    """Tests adding a single todo item."""
    todo = app.add_todo("Buy groceries")
    assert todo.id == 1
    assert todo.description == "Buy groceries"
    assert not todo.completed
    assert len(app.list_todos()) == 1
    assert app.list_todos()[0] == todo

    todo2 = app.add_todo("Walk the dog")
    assert todo2.id == 2
    assert todo2.description == "Walk the dog"
    assert not todo2.completed
    assert len(app.list_todos()) == 2
    assert app.list_todos()[1] == todo2

def test_list_todos_empty(app):
    """Tests listing todos when the list is empty."""
    assert app.list_todos() == []

def test_list_todos_multiple(app):
    """Tests listing multiple todo items."""
    todo1 = app.add_todo("Task A")
    todo2 = app.add_todo("Task B")
    todos = app.list_todos()
    assert len(todos) == 2
    assert todos[0] == todo1
    assert todos[1] == todo2

def test_list_todos_returns_copy(app):
    """Tests that list_todos returns a copy, not the internal list."""
    app.add_todo("Original task")
    todos = app.list_todos()
    todos.append(TodoItem(id=99, description="External task"))
    assert len(app.list_todos()) == 1

def test_mark_todo_complete_existing(app):
    """Tests marking an existing todo item as complete."""
    todo = app.add_todo("Finish report")
    completed_todo = app.mark_todo_complete(todo.id)
    assert completed_todo is not None
    assert completed_todo.id == todo.id
    assert completed_todo.description == todo.description
    assert completed_todo.completed is True
    assert app.list_todos()[0].completed is True

def test_mark_todo_complete_non_existent(app):
    """Tests marking a non-existent todo item as complete."""
    app.add_todo("Task 1")
    completed_todo = app.mark_todo_complete(999)
    assert completed_todo is None
    assert not app.list_todos()[0].completed

def test_remove_todo_existing(app):
    """Tests removing an existing todo item."""
    todo1 = app.add_todo("Clean room")
    todo2 = app.add_todo("Do laundry")
    removed_todo = app.remove_todo(todo1.id)
    assert removed_todo is not None
    assert removed_todo.id == todo1.id
    assert removed_todo.description == todo1.description
    assert removed_todo.completed == todo1.completed
    assert len(app.list_todos()) == 1
    assert app.list_todos()[0] == todo2

def test_remove_todo_non_existent(app):
    """Tests removing a non-existent todo item."""
    app.add_todo("Task to keep")
    removed_todo = app.remove_todo(999)
    assert removed_todo is None
    assert len(app.list_todos()) == 1

def test_remove_todo_from_empty_list(app):
    """Tests removing a todo from an empty list."""
    removed_todo = app.remove_todo(1)
    assert removed_todo is None
    assert len(app.list_todos()) == 0

def test_todo_item_dataclass():
    """Tests the TodoItem dataclass directly."""
    item = TodoItem(id=1, description="Test item")
    assert item.id == 1
    assert item.description == "Test item"
    assert item.completed is False

    item_completed = TodoItem(id=2, description="Completed item", completed=True)
    assert item_completed.completed is True

def test_id_generation(app):
    """Tests that IDs are generated sequentially and correctly."""
    todo1 = app.add_todo("First task")
    todo2 = app.add_todo("Second task")
    todo3 = app.add_todo("Third task")

    assert todo1.id == 1
    assert todo2.id == 2
    assert todo3.id == 3

    app.remove_todo(2)
    todo4 = app.add_todo("Fourth task")
    assert todo4.id == 4

def test_get_todo_by_id_helper(app):
    """Tests the internal _get_todo_by_id helper method."""
    todo1 = app.add_todo("Task A")
    todo2 = app.add_todo("Task B")

    found_todo = app._get_todo_by_id(todo1.id)
    assert found_todo == todo1

    found_todo = app._get_todo_by_id(todo2.id)
    assert found_todo == todo2

    not_found_todo = app._get_todo_by_id(999)
    assert not_found_todo is None

    empty_app = TodoApp()
    not_found_empty = empty_app._get_todo_by_id(1)
    assert not_found_empty is None