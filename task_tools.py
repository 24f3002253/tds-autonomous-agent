
import subprocess
from pathlib import Path

from workspace_manager import create_task_workspace


# Only these operations are exposed.
GIT_TIMEOUT = 20


def get_task_directory(task_id):
    return create_task_workspace(task_id)


def get_safe_file_path(task_id, filename):

    if not filename or filename in {".", "..", ".git"}:
        raise ValueError("Invalid filename.")

    if Path(filename).name != filename:
        raise ValueError("Only filenames without directory paths are allowed.")

    task_dir = get_task_directory(task_id)

    candidate = task_dir / filename

    if candidate.is_symlink():
        raise ValueError("Symbolic links are not allowed.")

    file_path = candidate.resolve()

    if not file_path.is_relative_to(task_dir.resolve()):
        raise ValueError("File path is outside the task workspace.")

    return file_path


def write_file(task_id, filename, content):

    file_path = get_safe_file_path(task_id, filename)

    if file_path.exists() and file_path.is_symlink():
        raise ValueError("Writing through symbolic links is not allowed.")

    file_path.write_bytes(content.encode("utf-8"))

    return {
        "success": True,
        "path": str(file_path),
        "bytes_written": file_path.stat().st_size
    }


def read_file(task_id, filename):

    file_path = get_safe_file_path(task_id, filename)

    if not file_path.is_file():
        raise FileNotFoundError(filename)

    return file_path.read_text(encoding="utf-8")


def run_git(task_id, arguments):

    task_dir = get_task_directory(task_id)

    result = subprocess.run(
        ["git"] + arguments,
        cwd=str(task_dir),
        capture_output=True,
        text=True,
        timeout=GIT_TIMEOUT,
        shell=False
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Git operation failed.\n"
            f"Command: git {' '.join(arguments)}\n"
            f"Return code: {result.returncode}\n"
            f"STDOUT: {result.stdout}\n"
            f"STDERR: {result.stderr}"
        )
    return result.stdout.strip()


# ---------------------------------
# APPROVED GIT OPERATIONS
# ---------------------------------

def git_init(task_id):

    return run_git(task_id, ["init"])


def git_configure_identity(task_id):

    run_git(
        task_id,
        ["config", "user.name", "TDS Agent"]
    )

    run_git(
        task_id,
        ["config", "user.email", "tds-agent@example.invalid"]
    )

    return "Git identity configured locally."


def git_add(task_id, filename):

    get_safe_file_path(task_id, filename)

    return run_git(
        task_id,
        ["add", "--", filename]
    )


def git_commit(task_id, message="Complete TDS task"):

    return run_git(
        task_id,
        ["commit", "-m", message]
    )


def git_blob_hash(task_id, filename):

    get_safe_file_path(task_id, filename)

    return run_git(
        task_id,
        ["hash-object", filename]
    )


def git_committed_blob_hash(task_id, filename):

    get_safe_file_path(task_id, filename)

    return run_git(
        task_id,
        ["rev-parse", f"HEAD:{filename}"]
    )


def git_status(task_id):

    return run_git(
        task_id,
        ["status", "--short"]
    )



def git_last_commit_message(task_id):
    """
    Returns the subject of the latest Git commit.
    """
    result = run_git(
        task_id,
        ["log", "-1", "--pretty=%s"]
    )

    return result.strip()

