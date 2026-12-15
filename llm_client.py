
from google import genai
import json
import asyncio
import time
import re

from config import GEMINI_API_KEY, GEMINI_MODEL


if not GEMINI_API_KEY:
    raise ValueError(
        "GEMINI_API_KEY is missing. Check your .env file."
    )


client = genai.Client(api_key=GEMINI_API_KEY)


class GeminiQuotaExhausted(Exception):
    """Raised while Gemini's daily quota is unavailable."""


_quota_blocked_until = 0.0


async def generate_content_with_retry(**kwargs):
    """Retry temporary failures and pause requests after quota exhaustion."""
    global _quota_blocked_until

    now = time.monotonic()
    if now < _quota_blocked_until:
        remaining = int(_quota_blocked_until - now)
        raise GeminiQuotaExhausted(
            f"Gemini quota cooldown active; approximately {remaining}s remain."
        )

    retryable = (
        "429", "500", "502", "503", "504",
        "unavailable", "resource_exhausted",
        "deadline exceeded", "timeout",
        "temporarily unavailable"
    )

    for attempt in range(4):
        try:
            return await client.aio.models.generate_content(**kwargs)

        except Exception as exc:
            error = str(exc).lower()

            daily_quota = any(term in error for term in (
                "per_day",
                "per day",
                "requests per day",
                "daily quota",
                "quota limit",
                "generate_content_free_tier_requests",
            ))

            if daily_quota:
                match = re.search(
                    r"retryDelay['\"]?\s*:\s*['\"]?(\d+(?:\.\d+)?)s",
                    error,
                    re.IGNORECASE,
                )
                delay = float(match.group(1)) if match else 3600.0
                delay = max(delay, 60.0)
                _quota_blocked_until = time.monotonic() + delay

                print(
                    f"[LLM] Daily Gemini quota exhausted. "
                    f"Pausing requests for approximately {int(delay)} seconds."
                )
                raise GeminiQuotaExhausted(
                    "Gemini daily quota exhausted; requests paused."
                ) from exc

            if not any(term in error for term in retryable):
                raise

            if attempt == 3:
                print("[LLM] Temporary Gemini retries exhausted.")
                raise

            delay = 2 ** (attempt + 1)
            print(
                f"[LLM] Temporary Gemini error. "
                f"Retry {attempt + 1}/3 in {delay}s."
            )
            await asyncio.sleep(delay)


SYSTEM_INSTRUCTION = """
You are a task-understanding assistant for an IITM
Tools in Data Science (TDS) Project 2 autonomous agent.

Your job is ONLY to understand and explain tasks.

Do not execute commands.
Do not write or modify files.
Do not submit answers.
Do not claim that you have completed a task.

Carefully analyze the task and explain:

1. TASK SUMMARY
   What is the task asking us to do?

2. REQUIRED STEPS
   List the steps needed to complete it, in order.

3. TOOLS REQUIRED
   Mention the likely tools, programming languages,
   libraries or services needed.

4. EXPECTED ANSWER
   Explain what the final answer should look like.

5. VALIDATION
   Explain how we can verify that the answer is correct.

6. RISKS OR UNCERTAINTIES
   Mention anything unclear or any important detail
   that must not be overlooked.

Important:
- Follow the exact task instructions.
- Preserve exact strings, filenames and commands.
- Never invent missing task requirements.
- Clearly identify anything you are uncertain about.
"""


async def understand_task(task):

    task_instructions = task.get(
        "original_message",
        ""
    )

    if not task_instructions.strip():
        raise ValueError("Task instructions are empty.")

    prompt = f"""
Understand the following TDS Project 2 task.

Task title: {task.get("title", "Unknown")}

Task ID: {task.get("task_id", "Unknown")}

Submission format:
{task.get("answer_format", "Not specified")}

Original task message:
----------------------
{task_instructions}
----------------------

Explain how this task should be approached.
Remember: do not execute anything or submit an answer.
"""

    response = await generate_content_with_retry(
        model=GEMINI_MODEL,
        contents=prompt,
        config={
            "system_instruction": SYSTEM_INSTRUCTION,
            "temperature": 0.2,
        }
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")

    return response.text



async def classify_message(message):

    prompt = f"""
Classify this message received from the IITM TDS Project 2 bot.

MESSAGE:
----------------------
{message}
----------------------

Choose exactly one category:

1. actionable_task
   A task requiring technical work.

2. manual_task
   A task the user intends to handle manually.
   This includes all Participation Guess tasks.

3. status_update
   General information about marks, attendance,
   deadlines, participation or group registration.

   Also include bot workflow notifications and reminders
   that explain how to use the TDS assignment system.

   Examples:
   - Open a question from Games before sending an answer.
   - Check /games often.
   - Use /test_agent to test your agent.
   - Questions may open at odd hours.

   These messages are not actionable assignment tasks.

4. irrelevant
   Anything unrelated to an assignment task.

For actionable_task, also identify its technical task_type:

- git:
  Tasks explicitly requiring Git operations, such as
  git init, git add, commits, Git blob hashes or
  Git repository operations.

- python:
  Tasks requiring Python programming, calculations,
  algorithms, data processing or script execution.

- unknown:
  Tasks that do not clearly fit either supported type,
  including unsupported SQL, API or other tasks.

For non-actionable categories, task_type must be null.

Return ONLY valid JSON:

{{
    "category": "actionable_task",
    "task_type": "git",
    "title": "Task title",
    "task_id": null,
    "submission_command": null,
    "answer_format": null,
    "requires_reply": false,
    "instructions": "Task instructions",
    "reason": "Classification reason"
}}

Important rules:

- Never invent a task ID.
- Never invent a submission command.
- submission_command must contain the exact command.
- answer_format must contain ONLY the expected format.
- Use null when information is absent.
- Preserve the original task instructions.
- All Participation Guess tasks are manual_task.
- Do not classify ordinary status messages as actionable.
- Do not classify a task as git merely because it mentions a file.
- If uncertain about the technical task type, use unknown.
- Return only JSON, without Markdown formatting.
- Classify TDS bot workflow notifications and usage
  reminders as status_update, not irrelevant.
"""

    response = await generate_content_with_retry(
        model=GEMINI_MODEL,
        contents=prompt,
        config={
            "temperature": 0.1,
            "response_mime_type": "application/json"
        }
    )

    if not response.text:
        raise RuntimeError(
            "Gemini returned an empty classification."
        )

    result = json.loads(response.text)

    allowed_categories = {
        "actionable_task",
        "manual_task",
        "status_update",
        "irrelevant"
    }

    allowed_task_types = {
        "git",
        "python",
        "unknown"
    }

    if result.get("category") not in allowed_categories:
        raise ValueError("Gemini returned an invalid category.")

    if result["category"] == "actionable_task":

        if result.get("task_type") not in allowed_task_types:
            raise ValueError("Gemini returned an invalid task type.")

    else:
        result["task_type"] = None

    return result




async def generate_python_script(task):

    prompt = f"""
You are generating a Python solution for an IITM TDS assignment.

Write a complete Python script that solves the task below.

TASK TITLE:
{task.get("title", "Unknown")}

TASK ID:
{task.get("task_id", "Unknown")}

TASK INSTRUCTIONS:
{task.get("original_message", "")}

STRICT RULES:
1. Return Python source code only. No Markdown fences.
2. Use Python standard-library modules only.
3. Do not use subprocess, os.system, eval or exec.
4. Do not access the internet or external services.
5. Do not access files outside the current working directory.
6. Create or modify only files required by the task.
7. Print the final answer clearly.
8. Do not invent missing information.
9. Follow exact strings, filenames and formats in the task.
10. If the task cannot be solved from the provided information,
    print a clear explanation instead of guessing.

The script will run inside a restricted Docker container.
"""

    response = await generate_content_with_retry(
        model=GEMINI_MODEL,
        contents=prompt,
        config={
            "temperature": 0.1
        }
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty script.")

    script = response.text.strip()

    # Remove Markdown code fences if Gemini includes them.
    if script.startswith("```"):
        lines = script.splitlines()

        if lines[-1].strip() == "```":
            lines = lines[1:-1]
        else:
            lines = lines[1:]

        script = "\n".join(lines).strip()

    if not script:
        raise RuntimeError("Generated Python script is empty.")

    return script



async def generate_operation_plan(task):

    prompt = f"""
You are planning a solution for an IITM TDS assignment.

Return a JSON object containing an ordered list of operations.

TASK:
{task.get("original_message", "")}

You may use ONLY these tools:

1. write_file
   Arguments: filename, content

2. read_file
   Arguments: filename

3. git_init
   Arguments: none

4. git_configure_identity
   Arguments: none

5. git_add
   Arguments: filename

6. git_commit
   Arguments: message

7. git_blob_hash
   Arguments: filename

8. git_committed_blob_hash
   Arguments: filename

9. git_status
   Arguments: none

RULES:
- Never invent task requirements.
- Follow the exact strings and filenames in the task.
- Use only the tools listed above.
- Do not generate shell commands or Python code.
- Keep operations in the correct execution order.
- If the task cannot be completed using these tools,
  return an empty operations list.
- Include the expected final answer separately.

Return JSON in this format:

{{
    "operations": [
        {{
            "tool": "write_file",
            "arguments": {{
                "filename": "example.txt",
                "content": "exact content"
            }}
        }}
    ],
    "expected_answer": "Expected answer format",
    "validation_notes": "How to verify the result"
}}
"""

    response = await generate_content_with_retry(
        model=GEMINI_MODEL,
        contents=prompt,
        config={
            "temperature": 0.1,
            "response_mime_type": "application/json"
        }
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty operation plan.")

    plan = json.loads(response.text)

    if not isinstance(plan.get("operations"), list):
        raise ValueError("Invalid operation plan.")

    return plan


