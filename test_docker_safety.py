
from pathlib import Path
from task_tools import write_file
from docker_runner import run_python_task

TASK_ID = "docker-safety-test"

print("=" * 50)
print("DOCKER SAFETY TESTS")
print("=" * 50)

# TEST 1: Timeout protection
print("\nTEST 1: Infinite loop timeout")

infinite_loop = """
while True:
    pass
"""

write_file(TASK_ID, "infinite.py", infinite_loop)

result = run_python_task(TASK_ID, "infinite.py")
print(result)

if not result.get("success") and "timed out" in result.get("error", "").lower():
    print("PASSED: Infinite loop was stopped.")
else:
    print("FAILED: Timeout protection did not behave as expected.")


# TEST 2: Host project files are not mounted
print("\nTEST 2: Workspace isolation")

isolation_script = """
from pathlib import Path

files = [
    "/workspace/.env",
    "/workspace/main.py",
    "/workspace/telegram_client.py"
]

for file in files:
    print(f"{file}: {Path(file).exists()}")
"""

write_file(TASK_ID, "isolation.py", isolation_script)

result = run_python_task(TASK_ID, "isolation.py")
print(result)

if result.get("success") and all(
    f"{path}: False" in result.get("stdout", "")
    for path in [
        "/workspace/.env",
        "/workspace/main.py",
        "/workspace/telegram_client.py"
    ]
):
    print("PASSED: Project files are not exposed in the container.")
else:
    print("FAILED: Check the container's mounted files.")


print("\nSAFETY TESTS COMPLETED")
