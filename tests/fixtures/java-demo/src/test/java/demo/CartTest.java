package demo;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.List;
import org.junit.jupiter.api.Test;

class CartTest {
    @Test
    void total() {
        assertEquals(15, Cart.total(List.of(10, 5)));
    }
}
