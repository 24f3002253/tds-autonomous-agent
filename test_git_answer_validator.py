
from git_answer_validator import validate_git_task


content = "The robots demand a vacation. 255F21F57FF3"
valid_hash = "fe1c7c427f75baf890f512582a431e5d23787097"

task = {
    "original_message": f"""
Create a file named awake.txt.

Its exact contents must be:

{content}

Do not add a trailing newline.

Then:
1. Initialize a Git repository.
2. Configure Git identity locally.
3. Stage awake.txt.
4. Commit the file with message: Complete TDS task
5. Calculate the Git blob hash of awake.txt.
6. Verify the committed blob hash matches the calculated hash.

Return the blob hash as the final answer.
"""
}

operations = [
    {"tool": "git_init", "result": "initialized"},
    {"tool": "git_add", "result": "staged"},
    {
    "tool": "git_commit",
    "arguments": {"message": "Complete TDS task"},
    "result": "committed"
    }
]


def run_test(name, actual_content, working_hash,
             committed_hash, status, ops, expected):

    print(f"\n{name}")

    result = validate_git_task(
        task,
        actual_content,
        working_hash,
        committed_hash,
        status,
        ops,
        "Complete TDS task"
    )

    print(result)

    assert result["validation_status"] == expected

    assert result["submission_ready"] == (
        expected == "validated"
    )


run_test(
    "TEST 1: Correct Git task",
    content, valid_hash, valid_hash, "", operations, "validated"
)

run_test(
    "TEST 2: Incorrect file content",
    content + "WRONG", valid_hash, valid_hash,
    "", operations, "failed"
)

run_test(
    "TEST 3: Different Git hashes",
    content, valid_hash, "0" * 40,
    "", operations, "failed"
)

run_test(
    "TEST 4: Dirty working tree",
    content, valid_hash, valid_hash,
    " M awake.txt", operations, "failed"
)

run_test(
    "TEST 5: Missing commit operation",
    content, valid_hash, valid_hash,
    "", [], "failed"
)

run_test(
    "TEST 6: Invalid hash",
    content, "invalid", valid_hash,
    "", operations, "review_required"
)







# TEST 7: Incorrect commit message
print("\nTEST 7: Incorrect commit message")

wrong_commit_operations = [
    {
        "tool": "git_commit",
        "arguments": {"message": "Wrong commit message"},
        "result": "committed"
    }
]

result = validate_git_task(
    task,
    content,
    valid_hash,
    valid_hash,
    "",
    wrong_commit_operations,
    "Complete TDS task"
)

print(result)

assert result["validation_status"] == "failed"
assert result["submission_ready"] is False
assert result["answer"] is None

print("PASSED: Incorrect commit message rejected.")


# TEST 8: Duplicate commit operations
print("\nTEST 8: Duplicate commit operations")

duplicate_commit_operations = [
    {
        "tool": "git_commit",
        "arguments": {"message": "Complete TDS task"},
        "result": "committed"
    },
    {
        "tool": "git_commit",
        "arguments": {"message": "Complete TDS task"},
        "result": "committed"
    }
]

result = validate_git_task(
    task,
    content,
    valid_hash,
    valid_hash,
    "",
    duplicate_commit_operations,
    "Complete TDS task"
)

print(result)

assert result["validation_status"] == "failed"
assert result["submission_ready"] is False
assert result["answer"] is None

print("PASSED: Duplicate commit operations rejected.")


print("\nALL GIT ANSWER VALIDATOR TESTS PASSED.")
