package demo;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import javax.xml.parsers.DocumentBuilderFactory;

public class Web {
    /** Returns the text of an uploaded file. */
    public static String readUpload(Path folder, String name) throws IOException {
        return Files.readString(folder.resolve(name));
    }

    public static String greet(String name) {
        return "<h1>Hello " + name + "</h1>";
    }

    /** Returns the text of the root element. */
    public static String xmlText(String xml) throws Exception {
        var factory = DocumentBuilderFactory.newInstance();
        var document = factory.newDocumentBuilder()
                .parse(new ByteArrayInputStream(xml.getBytes(StandardCharsets.UTF_8)));
        return document.getDocumentElement().getTextContent();
    }
}
