from telegram_client import is_known_status_message


tests = [

    ("/games", True),

    ("/test_agent", True),

    ("/test_agent abc123", True),

    (
        "Open a question from Games before sending an answer.",
        True
    ),

    (
        "That game or action is unavailable here.",
        True
    ),

    (
        "No answer was received.",
        True
    ),

    (
        "Incorrect. Send the Git blob hash...",
        True
    ),

    (
        "Agent, are you awake? Create a temporary Git repository.",
        False
    ),

    (
        "Write a Python program to calculate factorial.",
        False
    ),

    (
        "Participation Guess 3",
        False
    ),
]


passed = 0

for message, expected in tests:

    result = is_known_status_message(message)

    if result == expected:
        print("PASSED:", message)
        passed += 1

    else:
        print("FAILED:", message)
        print("Expected:", expected)
        print("Received:", result)


print("\nResults:", passed, "/", len(tests))

if passed != len(tests):
    raise SystemExit("Some tests failed.")

print("ALL STATUS FILTER TESTS PASSED.")