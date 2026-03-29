from dataclasses import dataclass
from typing import List, Optional


@dataclass
class TodoItem:
    """
    Represents a single todo item.

    Attributes:
        id (int): A unique identifier for the todo item.
        description (str): The description of the task.
        completed (bool): The completion status of the task. Defaults to False.
    """
    id: int
    description: str
    completed: bool = False


class TodoApp:
    """
    A simple in-memory todo application that allows adding, listing,
    marking as complete, and removing todo items.

    Examples:
        >>> app = TodoApp()
        >>> todo1 = app.add_todo("Buy groceries")
        >>> todo2 = app.add_todo("Walk the dog")
        >>> app.list_todos()
        [TodoItem(id=1, description='Buy groceries', completed=False),
         TodoItem(id=2, description='Walk the dog', completed=False)]

        >>> app.mark_todo_complete(1)
        TodoItem(id=1, description='Buy groceries', completed=True)
        >>> app.list_todos()
        [TodoItem(id=1, description='Buy groceries', completed=True),
         TodoItem(id=2, description='Walk the dog', completed=False)]

        >>> app.remove_todo(2)
        TodoItem(id=2, description='Walk the dog', completed=False)
        >>> app.list_todos()
        [TodoItem(id=1, description='Buy groceries', completed=True)]

        >>> app.remove_todo(99) # Non-existent ID
        None
    """

    def __init__(self) -> None:
        """
        Initializes the TodoApp with an empty list of todos and sets the
        next available ID.
        """
        self._todos: List[TodoItem] = []
        self._next_id: int = 1

    def _get_todo_by_id(self, todo_id: int) -> Optional[TodoItem]:
        """
        Helper method to find a todo item by its ID.

        Args:
            todo_id (int): The unique identifier of the todo item.

        Returns:
            Optional[TodoItem]: The TodoItem if found, otherwise None.
        """
        for todo in self._todos:
            if todo.id == todo_id:
                return todo
        return None

    def add_todo(self, description: str) -> TodoItem:
        """
        Adds a new todo item to the list.

        Args:
            description (str): The description of the task.

        Returns:
            TodoItem: The newly created todo item.

        Examples:
            >>> app = TodoApp()
            >>> todo = app.add_todo("Learn Python")
            >>> todo.description
            'Learn Python'
            >>> todo.completed
            False
        """
        new_todo = TodoItem(id=self._next_id, description=description)
        self._todos.append(new_todo)
        self._next_id += 1
        return new_todo

    def list_todos(self) -> List[TodoItem]:
        """
        Returns a list of all current todo items.

        Returns:
            List[TodoItem]: A list containing all todo items. A copy of the
                            internal list is returned to prevent external
                            modification.

        Examples:
            >>> app = TodoApp()
            >>> app.add_todo("Task A")
            >>> app.add_todo("Task B")
            >>> todos = app.list_todos()
            >>> len(todos)
            2
            >>> todos[0].description
            'Task A'
        """
        return list(self._todos)

    def mark_todo_complete(self, todo_id: int) -> Optional[TodoItem]:
        """
        Marks a specific todo item as complete.

        Args:
            todo_id (int): The unique identifier of the todo item to mark.

        Returns:
            Optional[TodoItem]: The updated TodoItem if found and marked,
                                otherwise None if the ID does not exist.

        Examples:
            >>> app = TodoApp()
            >>> todo = app.add_todo("Finish report")
            >>> completed_todo = app.mark_todo_complete(todo.id)
            >>> completed_todo.completed
            True
            >>> app.mark_todo_complete(999) # Non-existent ID
            None
        """
        todo = self._get_todo_by_id(todo_id)
        if todo:
            todo.completed = True
            return todo
        return None

    def remove_todo(self, todo_id: int) -> Optional[TodoItem]:
        """
        Removes a specific todo item from the list.

        Args:
            todo_id (int): The unique identifier of the todo item to remove.

        Returns:
            Optional[TodoItem]: The removed TodoItem if found and removed,
                                otherwise None if the ID does not exist.

        Examples:
            >>> app = TodoApp()
            >>> todo1 = app.add_todo("Clean room")
            >>> todo2 = app.add_todo("Do laundry")
            >>> removed_todo = app.remove_todo(todo1.id)
            >>> removed_todo.description
            'Clean room'
            >>> app.list_todos()[0].description
            'Do laundry'
            >>> app.remove_todo(999) # Non-existent ID
            None
        """
        for i, todo in enumerate(self._todos):
            if todo.id == todo_id:
                return self._todos.pop(i)
        return None