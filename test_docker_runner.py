
from task_tools import write_file
from docker_runner import run_python_task


TASK_ID = "docker-runner-test"

print("=" * 50)
print("DOCKER PYTHON RUNNER TEST")
print("=" * 50)

# Create a harmless test script in the task workspace.
script_content = """
print("Hello from inside Docker!")

total = sum(range(1, 101))
print("Sum from 1 to 100:", total)
"""

write_result = write_file(
    TASK_ID,
    "hello.py",
    script_content
)

print("\n1. Writing test script...")
print(write_result)

print("\n2. Running script inside Docker...")

result = run_python_task(TASK_ID, "hello.py")

print("\n3. Execution result:")
print(result)

if result.get("success"):
    print("\nDOCKER RUNNER TEST PASSED")
else:
    print("\nDOCKER RUNNER TEST FAILED")
