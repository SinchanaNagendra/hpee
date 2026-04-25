```python
import pytest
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

def test_singleton():
    singleton1 = Singleton()
    singleton2 = Singleton()

    assert singleton1 is singleton2

def test_singleton_class():
    singleton1 = SingletonClass()
    singleton2 = SingletonClass()

    assert singleton1 is singleton2

def test_singleton_thread_safety():
    singleton_instances = []

    def thread_func():
        singleton = Singleton()
        singleton_instances.append(singleton)

    threads = []
    for _ in range(10):
        thread = threading.Thread(target=thread_func)
        thread.start()
        threads.append(thread)

    for thread in threads:
        thread.join()

    assert len(set(singleton_instances)) == 1

def test_singleton_class_thread_safety():
    singleton_instances = []

    def thread_func():
        singleton = SingletonClass()
        singleton_instances.append(singleton)

    threads = []
    for _ in range(10):
        thread = threading.Thread(target=thread_func)
        thread.start()
        threads.append(thread)

    for thread in threads:
        thread.join()

    assert len(set(singleton_instances)) == 1

def test_singleton_multiple_instantiations():
    singleton1 = Singleton()
    singleton2 = Singleton()

    assert singleton1 is singleton2

    singleton1.attr = 'value'
    assert singleton2.attr == 'value'

def test_singleton_class_multiple_instantiations():
    singleton1 = SingletonClass()
    singleton2 = SingletonClass()

    assert singleton1 is singleton2

    singleton1.attr = 'value'
    assert singleton2.attr == 'value'

def test_singleton_instance_attributes():
    singleton1 = Singleton()
    singleton2 = Singleton()

    singleton1.attr = 'value1'
    singleton2.attr = 'value2'

    assert singleton1.attr == 'value2'
    assert singleton2.attr == 'value2'

def test_singleton_class_instance_attributes():
    singleton1 = SingletonClass()
    singleton2 = SingletonClass()

    singleton1.attr = 'value1'
    singleton2.attr = 'value2'

    assert singleton1.attr == 'value2'
    assert singleton2.attr == 'value2'
```