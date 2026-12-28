package demo;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class WebTest {
    @Test
    void inventory() {
        var inventory = new Inventory();
        inventory.add("pen", 2);
        inventory.add("pen", 3);
        assertEquals(5, inventory.count("pen"));
    }

    @Test
    void readUpload(@TempDir Path folder) throws Exception {
        Files.writeString(folder.resolve("a.txt"), "hi");
        assertEquals("hi", Web.readUpload(folder, "a.txt"));
    }

    @Test
    void pages() throws Exception {
        assertEquals("<h1>Hello Ann</h1>", Web.greet("Ann"));
        assertEquals("hi", Web.xmlText("<a>hi</a>"));
    }
}
