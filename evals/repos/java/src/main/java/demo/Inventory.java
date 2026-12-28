package demo;

import java.util.HashMap;
import java.util.Map;

public class Inventory {
    private final Map<String, Integer> items = new HashMap<>();

    public void add(String name, int quantity) {
        items.merge(name, quantity, Integer::sum);
    }

    public int count(String name) {
        return items.getOrDefault(name, 0);
    }
}
