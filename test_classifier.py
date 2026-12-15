
import asyncio
from pprint import pprint

from llm_client import classify_message


messages = {

    "GIT TASK": {
        "expected_category": "actionable_task",
        "expected_type": "git",
        "message": """
Agent, are you awake? (0 marks)

Create a temporary Git repository.
Create awake.txt and write exactly:
The robots demand a vacation. 255F21F57FE3

Commit the file and calculate its Git blob hash.

 /answer awake-995b75d7df HASH

Reply to this message to submit.
"""
    },

    "PYTHON TASK": {
        "expected_category": "actionable_task",
        "expected_type": "python",
        "message": """
Python Programming Challenge

Write a Python program that calculates
the sum of all prime numbers below 1000.

Return the numerical result.

 /answer python-prime-001 NUMBER
"""
    },

    "UNSUPPORTED TASK": {
        "expected_category": "actionable_task",
        "expected_type": "unknown",
        "message": """
SQL Challenge

Connect to the provided database,
execute the required SQL queries,
and return the requested result.

 /answer sql-challenge-001 TEXT
"""
    },

    "PARTICIPATION GUESS 1": {
        "expected_category": "manual_task",
        "expected_type": None,
        "message": """
Participation Guess

Estimate the total number of participants
in the course.

 /answer participation-1 ANSWER
"""
    },

    "PARTICIPATION GUESS 3": {
        "expected_category": "manual_task",
        "expected_type": None,
        "message": """
Participation Guess 3

Estimate the number of students
who will complete the assignment.

 /answer participation-3 NUMBER
"""
    },

    "STATUS UPDATE": {
        "expected_category": "status_update",
        "expected_type": None,
        "message": """
TDS 2026-09 Project 2

Total marks earned: 0.354

Attendance: Complete
Form a Group: Complete
Participation Guess: Graded
"""
    },

    "GAMES NOTIFICATION": {
        "expected_category": "status_update",
        "expected_type": None,
        "message": """
Open a question from Games before sending an answer.
"""
    },

    "IRRELEVANT MESSAGE": {
        "expected_category": "irrelevant",
        "expected_type": None,
        "message": """
Hello everyone!
Hope you are having a good day.
"""
    }
}


async def main():

    passed = 0
    failed = 0

    for title, test_case in messages.items():

        print("\n" + "=" * 60)
        print(title)
        print("=" * 60)

        try:

            result = await classify_message(
                test_case["message"]
            )

            pprint(result)

            actual_category = result.get("category")
            actual_type = result.get("task_type")

            expected_category = test_case["expected_category"]
            expected_type = test_case["expected_type"]

            category_ok = (
                actual_category == expected_category
            )

            type_ok = (
                actual_type == expected_type
            )

            if category_ok and type_ok:

                print("\nRESULT: PASSED")
                passed += 1

            else:

                print("\nRESULT: FAILED")
                print("Expected category:", expected_category)
                print("Actual category:", actual_category)
                print("Expected type:", expected_type)
                print("Actual type:", actual_type)

                failed += 1

        except Exception as error:

            print("\nERROR:", error)
            failed += 1

    print("\n" + "=" * 60)
    print("CLASSIFICATION TEST SUMMARY")
    print("=" * 60)

    print("Total:", len(messages))
    print("Passed:", passed)
    print("Failed:", failed)

    if failed == 0:
        print("\nALL CLASSIFICATION TESTS PASSED")
    else:
        print("\nSOME CLASSIFICATION TESTS FAILED")


if __name__ == "__main__":
    asyncio.run(main())
