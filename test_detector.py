
from task_detector import detect_task


git_task = """
Agent, are you awake? (0 marks)

Create a temporary Git repository.
Write the required file and commit it.

Deadline: 13 Dec, 05:56 am IST

/answer awake-995b75d7df HASH

Reply to this message to submit.
"""

participation_task = """
Participation Guess 2

How many students will answer this question?

/answer participation-2 ANSWER

Reply to this message to submit.
"""

ordinary_message = """
TDS 2026-09 Project 2

Total marks earned: 0.354

Use /test_agent to test your setup.
Check /games often.
"""


print("GIT TASK:")
print(detect_task(git_task))

print("\nPARTICIPATION TASK:")
print(detect_task(participation_task))

print("\nORDINARY MESSAGE:")
print(detect_task(ordinary_message))
