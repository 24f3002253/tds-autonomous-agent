
import re


def validate_python_output(task, output):
    """
    Independently validates supported integer-sum tasks.

    Supported requirements:
    - Exact output lines using 'Prints exactly:'
    - Inclusive integer sums using
      'sum of integers from X to Y'
    - Result formats such as 'SUM=55'

    Unsupported or ambiguous tasks require human review.
    """

    original_message = task.get("original_message") or ""

    # 1. Extract exact output requirements.
    expected_exact_lines = []

    for line in original_message.splitlines():
        line = line.strip()

        if "Prints exactly:" in line:
            expected = line.split("Prints exactly:", 1)[1].strip()
            if expected:
                expected_exact_lines.append(expected)

    # 2. Find a supported integer-sum requirement.
    sum_matches = re.findall(
        r"sum of integers from\s+(-?\d+)\s+to\s+(-?\d+)",
        original_message,
        re.IGNORECASE
    )

    if len(sum_matches) != 1:
        return {
            "validation_status": "review_required",
            "evidence": (
                "Could not identify exactly one supported "
                "integer-sum requirement."
            ),
            "submission_ready": False
        }

    start, end = map(int, sum_matches[0])

    # Calculate independently using Python's arithmetic.
    lower = min(start, end)
    upper = max(start, end)

    expected_sum = (lower + upper) * (upper - lower + 1) // 2

    # 3. Extract the requested result format.
    format_matches = re.findall(
        r"Prints the result as:\s*([A-Za-z_][A-Za-z0-9_]*)=(-?\d+)",
        original_message,
        re.IGNORECASE
    )

    if len(format_matches) != 1:
        return {
            "validation_status": "review_required",
            "evidence": (
                "Could not identify exactly one supported "
                "numeric output format."
            ),
            "submission_ready": False
        }

    output_label, stated_sum = format_matches[0]
    stated_sum = int(stated_sum)

    # 4. Check whether the task's expected answer is consistent.
    if stated_sum != expected_sum:
        return {
            "validation_status": "review_required",
            "evidence": (
                f"Task specification is inconsistent. "
                f"Calculated sum is {expected_sum}, "
                f"but the prompt states {stated_sum}."
            ),
            "submission_ready": False
        }

    # 5. Construct independently expected output.
    expected_result_line = f"{output_label}={expected_sum}"

    actual_lines = output.splitlines()

    # 6. Verify all required output lines.
    missing_lines = [
        line for line in expected_exact_lines
        if line not in actual_lines
    ]

    if expected_result_line not in actual_lines:
        missing_lines.append(expected_result_line)

    if missing_lines:
        return {
            "validation_status": "failed",
            "evidence": (
                "Output did not match independently calculated "
                "requirements. Missing or incorrect lines: "
                + ", ".join(missing_lines)
            ),
            "submission_ready": False
        }

    return {
        "validation_status": "validated",
        "evidence": (
            f"Independently calculated the inclusive sum "
            f"from {start} to {end}: {expected_sum}. "
            f"Verified the required output lines."
        ),
        "submission_ready": True
    }
