
import subprocess
from pathlib import Path

from task_tools import get_task_directory, get_safe_file_path


DOCKER_IMAGE = "python:3.12-slim"

# Fixed resource limits
MEMORY_LIMIT = "256m"
CPU_LIMIT = "1"
PROCESS_LIMIT = "64"
EXECUTION_TIMEOUT = 15


def run_python_task(task_id, script_name):
    """
    Execute one Python script inside a restricted Docker container.

    Only the task's workspace is mounted into the container.
    """

    # Accept only a simple Python filename
    if not script_name or Path(script_name).name != script_name:
        return {
            "success": False,
            "error": "Invalid script filename."
        }

    if not script_name.endswith(".py"):
        return {
            "success": False,
            "error": "Only Python scripts are allowed."
        }

    try:
        task_dir = get_task_directory(task_id)
        script_path = get_safe_file_path(task_id, script_name)

        if not script_path.is_file():
            return {
                "success": False,
                "error": f"Script not found: {script_name}"
            }

        # Docker Desktop accepts forward-slash Windows paths.
        mount_path = str(task_dir.resolve()).replace("\\", "/")

        command = [
            "docker", "run",
            "--rm",
            "--init",
            "--network", "none",
            "--memory", MEMORY_LIMIT,
            "--memory-swap", MEMORY_LIMIT,
            "--cpus", CPU_LIMIT,
            "--pids-limit", PROCESS_LIMIT,
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges:true",
            "--read-only",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=32m",
            "--mount",
            f"type=bind,source={mount_path},target=/workspace",
            "--workdir", "/workspace",
            "--user", "1000:1000",
            DOCKER_IMAGE,
            "python",
            f"/workspace/{script_name}"
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=EXECUTION_TIMEOUT,
            shell=False
        )

        return {
            "success": result.returncode == 0,
            "return_code": result.returncode,
            "stdout": result.stdout[:10000],
            "stderr": result.stderr[:10000]
        }

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "error": f"Execution timed out after {EXECUTION_TIMEOUT} seconds."
        }

    except FileNotFoundError:
        return {
            "success": False,
            "error": "Docker command or task script was not found."
        }

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
        }
