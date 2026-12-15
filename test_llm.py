
import asyncio

from llm_client import understand_task


sample_task = {
    "task_id": "awake-995b75d7df",
    "title": "Agent, are you awake?",
    "answer_format": "Git hash",
    "original_message": """
Agent, are you awake? (0 marks)

Create a temporary Git repository.

Create a file named awake.txt.

Write exactly this line into the file,
with no trailing newline:

The robots demand a vacation. 255F21F57FE3

Commit the file.

Calculate its 40-character Git blob hash.

Submit using:
/answer awake-995b75d7df HASH

Reply to this message to submit.
"""
}


async def main():

    print("Sending sample task to Gemini...\n")

    try:
        explanation = await understand_task(sample_task)

        print("=" * 60)
        print("GEMINI TASK UNDERSTANDING")
        print("=" * 60)

        print(explanation)

        print("\n" + "=" * 60)
        print("LLM TEST COMPLETED")
        print("=" * 60)

    except Exception as error:

        print("\nLLM ERROR:")
        print(error)


if __name__ == "__main__":
    asyncio.run(main())
