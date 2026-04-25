import os
import re
import subprocess
import time
from pathlib import Path

try:
    import docker
    from docker.errors import DockerException, NotFound
except ImportError:  # pragma: no cover - environment-dependent
    docker = None

    class DockerException(Exception):
        pass

    class NotFound(Exception):
        pass


class PythonRunner:
    PYTEST_TIMEOUT_SECONDS = 60
    CONTAINER_IMAGE = os.getenv("PYTEST_DOCKER_IMAGE", "ai-dev-orchestrator-pytest:latest")
    DOCKERFILE_RELATIVE_PATH = "docker/pytest-runner.Dockerfile"

    @staticmethod
    def run_pytest(directory: str):
        try:
            if not os.path.exists(directory):
                return False, f"Directory {directory} does not exist.", 0.0

            abs_directory = os.path.abspath(directory)

            if docker is None:
                print("[PythonRunner] EXECUTION_MODE=LOCAL_NO_DOCKER_SDK")
                print("[PythonRunner] Docker SDK not installed. Falling back to local pytest.")
                fallback_result = PythonRunner._run_pytest_locally(abs_directory)
                fallback_output = (
                    "Docker SDK not installed, falling back to local pytest.\n\n"
                    f"{fallback_result[1]}"
                )
                return fallback_result[0], fallback_output, fallback_result[2]

            try:
                print("[PythonRunner] EXECUTION_MODE=DOCKER_CONTAINER")
                print(f"[PythonRunner] Running tests in Docker container ({PythonRunner.CONTAINER_IMAGE})")
                return PythonRunner._run_pytest_in_container(abs_directory)
            except DockerException as e:
                print("[PythonRunner] EXECUTION_MODE=LOCAL_FALLBACK_DOCKER_ERROR")
                print(f"[PythonRunner] Docker unavailable ({e}). Falling back to local pytest.")
                fallback_result = PythonRunner._run_pytest_locally(abs_directory)
                fallback_output = f"Docker unavailable, falling back to local pytest. Reason: {e}\n\n{fallback_result[1]}"
                return fallback_result[0], fallback_output, fallback_result[2]

        except Exception as e:
            return False, f"Error running tests: {str(e)}", 0.0

    @staticmethod
    def _run_pytest_in_container(abs_directory: str):
        client = docker.from_env()
        client.ping()

        if not PythonRunner._ensure_pytest_image(client):
            raise DockerException(
                "Unable to prepare pytest image for container execution. "
                "Configure Docker networking or prebuild the image."
            )

        pytest_command = "pytest /workspace -v --tb=short --cov=/workspace --cov-report=term-missing"

        container = None
        try:
            container = client.containers.run(
                image=PythonRunner.CONTAINER_IMAGE,
                command=["sh", "-lc", pytest_command],
                volumes={abs_directory: {"bind": "/workspace", "mode": "rw"}},
                working_dir="/workspace",
                detach=True,
                stderr=True,
                stdout=True,
            )

            print(f"[PythonRunner] Container started: {container.short_id}")
            print(f"[PythonRunner] Mounted host path: {abs_directory} -> /workspace")

            start_time = time.time()
            output_lines = []
            for raw_line in container.logs(stream=True, stdout=True, stderr=True, follow=True):
                elapsed = time.time() - start_time
                if elapsed > PythonRunner.PYTEST_TIMEOUT_SECONDS:
                    print("[PythonRunner] Docker test run timed out. Killing container...")
                    container.kill()
                    return False, "Test execution timed out.", 0.0

                decoded = raw_line.decode("utf-8", errors="replace")
                if decoded:
                    output_lines.append(decoded)
                    for line in decoded.rstrip().splitlines():
                        print(f"[Docker][pytest] {line}")

            result = container.wait(timeout=5)
            output = "".join(output_lines)
            success = result.get("StatusCode", 1) == 0
            coverage = PythonRunner._extract_coverage(output, success)
            print(f"[PythonRunner] Docker test run completed. status={result.get('StatusCode', 1)} coverage={coverage}%")
            return success, output, coverage

        except Exception as e:
            if container is not None:
                try:
                    container.kill()
                except (DockerException, NotFound):
                    pass

            if "Read timed out" in str(e) or "timed out" in str(e).lower():
                return False, "Test execution timed out.", 0.0
            raise
        finally:
            if container is not None:
                try:
                    print(f"[PythonRunner] Removing container: {container.short_id}")
                    container.remove(force=True)
                except (DockerException, NotFound):
                    pass

    @staticmethod
    def _run_pytest_locally(abs_directory: str):
        print(f"[PythonRunner] Running local pytest in: {abs_directory}")
        command = [
            "pytest",
            abs_directory,
            "-v",
            "--tb=short",
            f"--cov={abs_directory}",
            "--cov-report=term-missing",
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=PythonRunner.PYTEST_TIMEOUT_SECONDS,
            )

            output = result.stdout + result.stderr
            success = result.returncode == 0
            coverage = PythonRunner._extract_coverage(output, success)

            return success, output, coverage

        except subprocess.TimeoutExpired:
            return False, "Test execution timed out.", 0.0

    @staticmethod
    def _extract_coverage(output: str, success: bool) -> float:
        cov_match = re.search(r"TOTAL.*?(\d+)%", output)
        if cov_match:
            return float(cov_match.group(1))
        if success:
            return 100.0
        return 0.0

    @staticmethod
    def _ensure_pytest_image(client) -> bool:
        try:
            client.images.get(PythonRunner.CONTAINER_IMAGE)
            print(f"[PythonRunner] Using existing Docker image: {PythonRunner.CONTAINER_IMAGE}")
            return True
        except Exception:
            pass

        repo_root = Path(__file__).resolve().parents[3]
        dockerfile_path = repo_root / PythonRunner.DOCKERFILE_RELATIVE_PATH

        if not dockerfile_path.exists():
            print(f"[PythonRunner] Dockerfile not found: {dockerfile_path}")
            return False

        print(
            "[PythonRunner] Pytest Docker image not found. "
            f"Building {PythonRunner.CONTAINER_IMAGE} from {dockerfile_path}..."
        )
        try:
            _, build_logs = client.images.build(
                path=str(repo_root),
                dockerfile=PythonRunner.DOCKERFILE_RELATIVE_PATH,
                tag=PythonRunner.CONTAINER_IMAGE,
                rm=True,
            )
            for entry in build_logs:
                if "stream" in entry:
                    for line in entry["stream"].rstrip().splitlines():
                        print(f"[Docker][build] {line}")
            print(f"[PythonRunner] Built Docker image: {PythonRunner.CONTAINER_IMAGE}")
            return True
        except Exception as exc:
            print(f"[PythonRunner] Failed to build Docker image: {exc}")
            return False