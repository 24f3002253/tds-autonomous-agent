
from answer_validator import validate_python_output


task = {
    "original_message": """
Create a Python solution that:

1. Prints exactly: TDS controller test successful
2. Calculates the sum of integers from 1 to 10.
3. Prints the result as: SUM=55

Use Python only. No external packages are needed.
"""
}


def run_test(name, output, expected_status):
    print(f"\n{name}")

    result = validate_python_output(task, output)

    print(result)

    assert result["validation_status"] == expected_status
    assert result["submission_ready"] == (
        expected_status == "validated"
    )


# TEST 1: Correct answer
run_test(
    "TEST 1: Correct output",
    "TDS controller test successful\nSUM=55",
    "validated"
)

# TEST 2: Incorrect answer
run_test(
    "TEST 2: Wrong calculation",
    "TDS controller test successful\nSUM=54",
    "failed"
)

# TEST 3: Missing output
run_test(
    "TEST 3: Missing output",
    "Hello World",
    "failed"
)

# TEST 4: Unsupported task
unsupported_task = {
    "original_message": "Write a Python program."
}

result = validate_python_output(unsupported_task, "Anything")

print("\nTEST 4: Unsupported task")
print(result)

assert result["validation_status"] == "review_required"
assert result["submission_ready"] is False

# TEST 5: Contradictory task specification
contradictory_task = {
    "original_message": """
Calculate the sum of integers from 1 to 10.
Prints the result as: SUM=54
"""
}

result = validate_python_output(
    contradictory_task,
    "SUM=54"
)

print("\nTEST 5: Contradictory task")
print(result)

assert result["validation_status"] == "review_required"
assert result["submission_ready"] is False

# TEST 6: Different integer range
different_task = {
    "original_message": """
Calculate the sum of integers from 1 to 100.
Prints the result as: TOTAL=5050
"""
}

result = validate_python_output(
    different_task,
    "TOTAL=5050"
)

print("\nTEST 6: Different integer range")
print(result)

assert result["validation_status"] == "validated"
assert result["submission_ready"] is True

print("\nALL ANSWER VALIDATOR TESTS PASSED.")
