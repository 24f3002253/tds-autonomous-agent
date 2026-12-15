
from pathlib import Path
import re


BASE_DIR = Path(__file__).resolve().parent

WORKSPACE_DIR = BASE_DIR / "workspace"


def initialize_workspace():

    WORKSPACE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("[WORKSPACE] Workspace directory initialized.")


def create_task_workspace(task_id):

    if not task_id:
        raise ValueError("Task ID cannot be empty.")

    # Only allow safe directory names.
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", task_id):
        raise ValueError("Invalid task ID.")

    task_dir = WORKSPACE_DIR / task_id

    task_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    resolved_path = task_dir.resolve()

    # Ensure the resulting directory remains inside workspace.
    if not resolved_path.is_relative_to(WORKSPACE_DIR.resolve()):
        raise ValueError("Workspace path is outside the allowed directory.")

    return resolved_path


def get_workspace_path(task_id):

    if not re.fullmatch(r"[a-zA-Z0-9_-]+", task_id):
        raise ValueError("Invalid task ID.")

    task_dir = (WORKSPACE_DIR / task_id).resolve()

    if not task_dir.is_relative_to(WORKSPACE_DIR.resolve()):
        raise ValueError("Invalid workspace path.")

    return task_dir
