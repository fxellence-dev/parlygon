package demo;

import java.util.List;

public class Cart {
    public static int total(List<Integer> prices) {
        return prices.stream().mapToInt(Integer::intValue).sum();
    }
}
