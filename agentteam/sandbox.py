"""Runs project code in containers. Agent-written code only ever runs in run_tests: offline, read-only source."""

import hashlib
import os
import subprocess
import uuid
from pathlib import Path

from .settings import RUNS
from .stacks import Stack

ENV = {**os.environ, "DOCKER_CONTEXT": os.environ.get("AGENTTEAM_DOCKER_CONTEXT", "colima-agentteam")}
TIMEOUT = 300


def check_ready() -> None:
    try:
        ready = subprocess.run(["docker", "info"], env=ENV, capture_output=True, timeout=60, check=False).returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        ready = False
    if not ready:  # with the mount, because without it Colima shows the VM the whole home folder
        raise RuntimeError(
            "Coding tasks run in a sandbox, and it is not running. Install it once with 'brew install colima docker', then start it"
            f" with: colima start --profile agentteam --activate=false --cpu 4 --memory 8 --disk 30 --mount '{RUNS}:w'. On Linux and WSL2, see step 6 of docs/install.md."
        )


def build_image(repo: Path, stack: Stack) -> str:
    """Bake dependencies into an image. Call before any agent edit: this step has network access."""
    check_ready()
    dockerfile = f"""FROM {stack.base_image}
RUN useradd -m agent && mkdir -p /home/agent/work && chown agent /home/agent/work
USER agent
ENV HOME=/home/agent MAVEN_CONFIG=/home/agent/.m2
WORKDIR /home/agent/work
COPY --chown=agent . .
RUN {stack.fetch}
"""
    key = hashlib.sha256(dockerfile.encode())
    for name in stack.manifests:
        if (repo / name).is_file():
            key.update(name.encode() + (repo / name).read_bytes())
    tag = f"agentteam-{stack.name}:{key.hexdigest()[:16]}"
    if subprocess.run(["docker", "image", "inspect", tag], env=ENV, capture_output=True, check=False).returncode == 0:
        return tag
    built = subprocess.run(
        ["docker", "build", "-t", tag, "-f", "-", str(repo)],
        input=dockerfile, env=ENV, capture_output=True, text=True, timeout=1800, check=False,
    )
    if built.returncode:
        raise RuntimeError(f"Could not install dependencies:\n{(built.stdout + built.stderr)[-4000:]}")
    return tag


def run_tests(repo: Path, image: str, stack: Stack) -> tuple[bool, str]:
    name = f"agentteam-{uuid.uuid4().hex[:12]}"
    # Same path as the image build, so editable installs resolve to the new source.
    script = f"cd ~/work && find . -mindepth 1 -delete && cp -R /src/. . && {stack.test}"
    cmd = [
        "docker", "run", "--rm", "--name", name, "--network", "none", "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges", "--pids-limit", "512", "--memory", "3g", "--cpus", "2",
        "-v", f"{repo}:/src:ro", image, "sh", "-c", script,
    ]  # fmt: skip
    try:
        done = subprocess.run(cmd, env=ENV, capture_output=True, text=True, errors="replace", timeout=TIMEOUT, check=False)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], env=ENV, capture_output=True, check=False)
        return False, f"Tests timed out after {TIMEOUT}s"
    if done.returncode == 125:  # docker itself failed: not a test result
        raise RuntimeError(f"Sandbox failed: {done.stderr}")
    return done.returncode == 0, (done.stdout + done.stderr)[-6000:]
