import shutil
import uuid

import pytest

from agentteam import sandbox, stacks
from agentteam.cli import RUNS, start

pytestmark = pytest.mark.docker

PROBE = {
    "python": (
        "tests/test_probe.py",
        ("import socket, pytest\n"
        "def test_offline():\n"
        "    with pytest.raises(OSError):\n"
        "        socket.create_connection(('1.1.1.1', 443), timeout=3)\n"
        "def test_source_is_read_only():\n"
        "    with pytest.raises(OSError):\n"
        "        open('/src/evil', 'w')\n"),
        "cart.py",
        "def total(prices):\n    return 0\n",
    ),
    "java": (
        "src/test/java/demo/ProbeTest.java",
        ("package demo;\n"
        "import static org.junit.jupiter.api.Assertions.assertThrows;\n"
        "import org.junit.jupiter.api.Test;\n"
        "class ProbeTest {\n"
        "  @Test void offline() { assertThrows(java.io.IOException.class, () -> {\n"
        "    try (var s = new java.net.Socket()) {\n"
        '      s.connect(new java.net.InetSocketAddress("1.1.1.1", 443), 3000); } }); }\n'
        "  @Test void readOnly() { assertThrows(java.io.IOException.class, () ->\n"
        '    java.nio.file.Files.writeString(java.nio.file.Path.of("/src/evil"), "x")); }\n'
        "}\n"),
        "src/main/java/demo/Cart.java",
        ("package demo;\npublic class Cart {\n"
        "  public static int total(java.util.List<Integer> p) { return 0; }\n}\n"),
    ),
}


@pytest.mark.parametrize("name", ["python", "java"])
def test_isolation_and_results(demo, name):
    runs = RUNS / f"test-{uuid.uuid4().hex[:8]}"  # must be under .runs: the VM sees nothing else
    try:
        repo = runs / start(demo(name), "t", runs)["run_id"] / "repo"
        stack = stacks.detect(repo)
        assert stack.name == name
        image = sandbox.build_image(repo, stack)
        probe, probe_code, impl, broken = PROBE[name]
        (repo / probe).write_text(probe_code)
        ok, out = sandbox.run_tests(repo, image, stack)
        assert ok, out
        (repo / impl).write_text(broken)  # proves the new source is what gets tested
        assert not sandbox.run_tests(repo, image, stack)[0]
    finally:
        shutil.rmtree(runs)


NEW_LIBRARY = {
    "python": (
        "pyproject.toml",
        'version = "0.1.0"',
        'version = "0.1.0"\ndependencies = ["humanize==4.9.0"]',
        "tests/test_lib.py",
        "import humanize\ndef test_lib(): assert humanize.intcomma(1000) == '1,000'\n",
    ),
    "java": (
        "pom.xml",
        "<dependencies>",
        ("<dependencies><dependency><groupId>org.apache.commons</groupId>"
        "<artifactId>commons-lang3</artifactId><version>3.17.0</version></dependency>"),
        "src/test/java/demo/LibTest.java",
        ("package demo;\nclass LibTest { @org.junit.jupiter.api.Test void lib() {\n"
        '  org.junit.jupiter.api.Assertions.assertEquals("Ab", org.apache.commons.lang3.StringUtils.capitalize("ab"));\n'
        "} }\n"),
    ),
}


@pytest.mark.parametrize("name", ["python", "java"])
def test_new_library_works_offline(demo, name):
    runs = RUNS / f"test-{uuid.uuid4().hex[:8]}"
    try:
        repo = runs / start(demo(name), "t", runs)["run_id"] / "repo"
        stack = stacks.by_name(name)
        manifest, old, new, test_file, code = NEW_LIBRARY[name]
        (repo / manifest).write_text((repo / manifest).read_text().replace(old, new, 1))
        image = sandbox.build_image(repo, stack)
        (repo / test_file).write_text(code)
        ok, out = sandbox.run_tests(repo, image, stack)
        assert ok, out
    finally:
        shutil.rmtree(runs)
