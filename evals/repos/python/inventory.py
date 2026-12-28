class Inventory:
    def __init__(self):
        self._items = {}

    def add(self, name, quantity):
        self._items[name] = self._items.get(name, 0) + quantity

    def count(self, name):
        return self._items.get(name, 0)
