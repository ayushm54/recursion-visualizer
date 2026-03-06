"""Docker-based sandboxed code executor.

Runs instrumented user code inside isolated Docker containers with
strict resource limits (CPU, memory, time, no network). Falls back
to subprocess-based execution for local development when Docker is
unavailable.
"""

from __future__ import annotations

import asyncio
import logging
import tempfile
import os
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

SANDBOX_IMAGES = {
    "python": "recursion-viz-python:latest",
    "javascript": "recursion-viz-node:latest",
    "java": "recursion-viz-java:latest",
    "cpp": "recursion-viz-cpp:latest",
    "c": "recursion-viz-cpp:latest",
}

FILE_EXTENSIONS = {
    "python": ".py",
    "javascript": ".js",
    "java": ".java",
    "cpp": ".cpp",
    "c": ".c",
}

RUN_COMMANDS = {
    "python": ["python3", "/sandbox/code.py"],
    "javascript": ["node", "/sandbox/code.js"],
    "java": ["bash", "-c", "cd /sandbox && javac Solution.java && java Solution"],
    "cpp": ["bash", "-c", "cd /sandbox && g++ -o code code.cpp && ./code"],
    "c": ["bash", "-c", "cd /sandbox && gcc -o code code.c && ./code"],
}


@dataclass
class ExecutionResult:
    stdout: str
    stderr: str
    exit_code: int
    timed_out: bool = False


class DockerRunner:
    """Executes code in Docker containers with resource constraints."""

    def __init__(
        self,
        timeout: int = 30,
        memory_limit: str = "128m",
        cpu_period: int = 100000,
        cpu_quota: int = 50000,
    ) -> None:
        self.timeout = timeout
        self.memory_limit = memory_limit
        self.cpu_period = cpu_period
        self.cpu_quota = cpu_quota
        self._docker_available: bool | None = None

    async def execute(self, code: str, language: str) -> ExecutionResult:
        """Execute code, trying Docker first then falling back to subprocess."""
        if await self._is_docker_available():
            return await self._run_in_docker(code, language)
        return await self._run_in_subprocess(code, language)

    async def _is_docker_available(self) -> bool:
        if self._docker_available is not None:
            return self._docker_available
        try:
            proc = await asyncio.create_subprocess_exec(
                "docker", "info",
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await proc.wait()
            self._docker_available = proc.returncode == 0
        except FileNotFoundError:
            self._docker_available = False
        return self._docker_available

    async def _run_in_docker(self, code: str, language: str) -> ExecutionResult:
        image = SANDBOX_IMAGES.get(language)
        if not image:
            return ExecutionResult("", f"Unsupported language: {language}", 1)

        ext = FILE_EXTENSIONS[language]
        filename = "Solution.java" if language == "java" else f"code{ext}"
        cmd = RUN_COMMANDS[language]

        with tempfile.TemporaryDirectory() as tmpdir:
            code_path = Path(tmpdir) / filename
            code_path.write_text(code)

            docker_cmd = [
                "docker", "run", "--rm",
                "--network", "none",
                "--memory", self.memory_limit,
                "--cpu-period", str(self.cpu_period),
                "--cpu-quota", str(self.cpu_quota),
                "--pids-limit", "64",
                "--read-only",
                "--tmpfs", "/tmp:size=10m",
                "-v", f"{tmpdir}:/sandbox:ro",
                image,
            ] + cmd

            return await self._run_process(docker_cmd)

    async def _run_in_subprocess(self, code: str, language: str) -> ExecutionResult:
        """Fallback: run directly via subprocess (dev mode only)."""
        ext = FILE_EXTENSIONS.get(language)
        if not ext:
            return ExecutionResult("", f"Unsupported language: {language}", 1)

        with tempfile.TemporaryDirectory() as tmpdir:
            filename = "Solution.java" if language == "java" else f"code{ext}"
            code_path = Path(tmpdir) / filename
            code_path.write_text(code)

            if language == "python":
                cmd = ["python3", str(code_path)]
            elif language == "javascript":
                cmd = ["node", str(code_path)]
            elif language == "java":
                cmd = ["bash", "-c", f"cd {tmpdir} && javac Solution.java && java Solution"]
            elif language in ("cpp", "c"):
                out_path = Path(tmpdir) / "code"
                compiler = "g++" if language == "cpp" else "gcc"
                cmd = ["bash", "-c", f"{compiler} -o {out_path} {code_path} && {out_path}"]
            else:
                return ExecutionResult("", f"Unsupported language: {language}", 1)

            return await self._run_process(cmd)

    async def _run_process(self, cmd: list[str]) -> ExecutionResult:
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            )
            try:
                stdout_bytes, stderr_bytes = await asyncio.wait_for(
                    proc.communicate(), timeout=self.timeout
                )
                return ExecutionResult(
                    stdout=stdout_bytes.decode("utf-8", errors="replace"),
                    stderr=stderr_bytes.decode("utf-8", errors="replace"),
                    exit_code=proc.returncode or 0,
                )
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()
                return ExecutionResult(
                    stdout="",
                    stderr=f"Execution timed out after {self.timeout}s",
                    exit_code=124,
                    timed_out=True,
                )
        except Exception as e:
            logger.exception("Execution failed")
            return ExecutionResult("", str(e), 1)
