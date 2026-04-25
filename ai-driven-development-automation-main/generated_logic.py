```python
import threading

class Singleton:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(Singleton, cls).__new__(cls)
        return cls._instance

# Example usage:
def test_singleton():
    singleton1 = Singleton()
    singleton2 = Singleton()

    print(singleton1 is singleton2)  # Should print: True

# Test the singleton pattern in multiple threads
def thread_func():
    singleton = Singleton()
    print(singleton)

threads = []
for _ in range(10):
    thread = threading.Thread(target=thread_func)
    thread.start()
    threads.append(thread)

for thread in threads:
    thread.join()

# Using a metaclass to implement the Singleton pattern
class SingletonMeta(type):
    _instances = {}
    _lock = threading.Lock()

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            with cls._lock:
                if cls not in cls._instances:
                    cls._instances[cls] = super(SingletonMeta, cls).__call__(*args, **kwargs)
        return cls._instances[cls]

class SingletonClass(metaclass=SingletonMeta):
    pass

# Example usage:
def test_singleton_class():
    singleton1 = SingletonClass()
    singleton2 = SingletonClass()

    print(singleton1 is singleton2)  # Should print: True
```