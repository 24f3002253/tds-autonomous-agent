
from workspace_manager import (
    initialize_workspace,
    create_task_workspace,
    get_workspace_path
)


initialize_workspace()

task_id = "awake-995b75d7df"

print("\nCreating task workspace...")

path = create_task_workspace(task_id)

print("Workspace created:", path)

print("\nRetrieving workspace...")

retrieved_path = get_workspace_path(task_id)

print("Workspace retrieved:", retrieved_path)

print("\nPaths match:", path == retrieved_path)
