
import re
import asyncio

from telethon import TelegramClient, events
from config import ENABLE_AUTOMATIC_SUBMISSION

from config import (
    API_ID,
    API_HASH,
    SESSION_NAME,
    BOT_USERNAME,
    GROUP_NAME
)
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from database import (
    initialize_database,
    save_task,
    update_task_status,
    update_task_validation,
    get_processed_message,
    save_processed_message,
    begin_task_submission,
    finish_task_submission,
    recover_uncertain_submissions,
    get_all_tasks,
    get_deadline_state
)

from llm_client import (
    classify_message
  
)

from config import ENABLE_AUTOMATIC_EXECUTION
from task_controller import execute_routed_task,build_submission_command

from database import (
    get_last_scanned_message_id,
    update_last_scanned_message_id,
    begin_task_submission,
    finish_task_submission,
    get_deadline_state
)

recovery_lock = asyncio.Lock()
message_processing_lock = asyncio.Lock()
pending_task_lock = asyncio.Lock()

client = TelegramClient(
    SESSION_NAME,
    API_ID,
    API_HASH
)

seen_messages = {}


# Python-enforced manual exclusions.
MANUAL_TASK_IDS = {
    "participation-1",
    "participation-2"
}



def get_deadline_state(deadline_text):

    if not deadline_text:
        return "unknown"

    text = str(deadline_text).strip()
    text = text.replace(" IST", "").strip()

    formats = [
        "%d %b, %I:%M %p",
        "%d %b %Y, %I:%M %p",
        "%d %B, %I:%M %p",
        "%d %B %Y, %I:%M %p"
    ]

    now = datetime.now(ZoneInfo("Asia/Kolkata"))

    for date_format in formats:

        try:
            deadline = datetime.strptime(text, date_format)

            if "%Y" not in date_format:
                deadline = deadline.replace(year=now.year)

            deadline = deadline.replace(
                tzinfo=ZoneInfo("Asia/Kolkata")
            )

            if now >= deadline:
                return "expired"

            return "future"

        except ValueError:
            continue

    return "unknown"


def is_manual_message(message):

    message = message.lower()

    patterns = [
        r"\bparticipation\s+guess(?:\s*#?\s*\d+)?\b",
        r"\bparticipation-\d+\b"
    ]

    return any(
        re.search(pattern, message)
        for pattern in patterns
    )


def is_manual_task(task, original_message=""):

    task_id = (task.get("task_id") or "").lower()
    title = (task.get("title") or "").lower()
    original = original_message.lower()

    if task_id in MANUAL_TASK_IDS:
        return True

    if "participation guess" in title:
        return True

    if re.search(r"participation\s+guess", original):
        return True

    return False


def extract_deadline(message):

    match = re.search(
        r"Deadline:\s*(.+)",
        message,
        re.IGNORECASE
    )

    return match.group(1).strip() if match else None


def prepare_task(result, original_message):

    command = result.get("submission_command")
    task_id = result.get("task_id")

    answer_format = result.get("answer_format")

    # Recover answer format from the command if needed.
    if command and not answer_format:

        match = re.search(
            r"^/answer\s+\S+\s+(\S+)$",
            command.strip()
        )

        if match:
            answer_format = match.group(1)

    return {
        "task_id": task_id,
        "category": result.get("category"),
        "task_type": result.get("task_type") or "unknown",
        "title": result.get("title") or "Untitled task",
        "original_message": original_message,
        "submission_command": command,
        "answer_format": answer_format,
        "deadline": extract_deadline(original_message),
        "requires_reply": bool(
            result.get("requires_reply")
            or re.search(
                r"reply to this message to submit",
                original_message,
                re.IGNORECASE
            )
        )
        
    }

def is_known_status_message(message):
    text = message.strip().lower()

    exact_messages = {
        "/games",
        "/test_agent",
        "open a question from games before sending an answer.",
        "that game or action is unavailable here.",
        "no answer was received.",
        "correct.",
        "answer accepted.",
        "submission successful.",
        "no active games.",
    }

    if text in exact_messages:
        return True

    # Ignore standalone Git SHA-1 hashes returned as bot output.
    if re.fullmatch(r"[0-9a-f]{40}", text):
        return True

    if re.fullmatch(r"/test_agent(?:\s+\S+)?", text):
        return True

    # TDS bot clarification/status messages about missing Games prompts.
    if "games" in text and any(phrase in text for phrase in (
        "actual question regarding",
        "specific question from",
        "specific question regarding",
        "question from the games",
        "question from games",
        "question ... missing",
        "missing from your prompt",
        "was not provided in the prompt",
        "please provide the specific dataset",
        "please provide the details or text",
        "provide the details or text of the question",
    )):
        return True

    if text.startswith("incorrect. send the git blob hash"):
        return True

    if "— results" in text or "- results" in text:
        return True

    if "notifications sent;" in text and "students submitted;" in text:
        return True

    if any(phrase in text for phrase in (
        "median time to first correct answer",
        "accuracy among students who submitted",
        "common failures:",
    )):
        return True

    if re.search(
        r"—\s*results\b|-\s*results\b|\b\d+\s+students?\s+submitted\b",
        text,
        re.I,
    ):
        return True

    return False

def build_submission_command(task, answer):

    command = task.get("submission_command")

    if not command or answer is None or str(answer).strip() == "":
        raise ValueError(
            "Missing submission command or answer."
        )

    # Only replace an explicit answer placeholder.
    placeholder = re.compile(
        r"(?i)(?:\bANSWER\b|\bHASH\b|"
        r"<answer>|<hash>|\{answer\}|\{hash\})\s*$"
    )

    if not placeholder.search(command.strip()):
        raise ValueError(
            "Submission command has no recognized answer placeholder."
        )

    return placeholder.sub(
        lambda match: answer,
        command.strip()
    )


async def submit_task_answer(task, answer, chat_id, message_id):

    task_id = task.get("task_id")

    if not task_id:
        return {
            "success": False,
            "status": "review_required",
            "reason": "Missing task ID."
        }

    # Independent deadline protection.
    deadline_state = get_deadline_state(task.get("deadline"))

    if deadline_state != "future":
        print("[SUBMISSION] Blocked. Deadline:", deadline_state)

        return {
            "success": False,
            "status": "review_required",
            "reason": "Deadline expired or could not be verified."
        }

    try:
        command = build_submission_command(task, answer)

    except ValueError as error:
        print("[SUBMISSION] Cannot build command:", error)

        return {
            "success": False,
            "status": "review_required",
            "reason": str(error)
        }

    claimed = begin_task_submission(
        task_id,
        chat_id,
        message_id
    )

    if not claimed:
        print("[SUBMISSION] Submission not claimed.")

        return {
            "success": False,
            "status": "submission_not_claimed"
        }

    try:
        print("[SUBMISSION] Sending validated answer...")

        sent_message = await client.send_message(
            chat_id,
            command,
            reply_to=message_id if task.get("requires_reply") else None
        )

        recorded = finish_task_submission(
            task_id,
            chat_id,
            message_id,
            "sent",
            telegram_message_id=sent_message.id
        )

        if not recorded:
            print("[SUBMISSION] WARNING: Message sent but DB update failed.")

            return {
                "success": False,
                "status": "sent_but_unrecorded",
                "telegram_message_id": sent_message.id
            }

        print("[SUBMISSION] Successfully sent:", sent_message.id)

        return {
            "success": True,
            "status": "sent",
            "telegram_message_id": sent_message.id
        }

    except Exception as error:

        print("[SUBMISSION ERROR]", error)

        finish_task_submission(
            task_id,
            chat_id,
            message_id,
            "submission_unknown",
            response=str(error)
        )

        return {
            "success": False,
            "status": "submission_unknown",
            "error": str(error)
        }

async def handle_bot_message(event, edited=False):

    message = event.raw_text or ""

    if not message.strip():
        return True

    chat_id = event.chat_id
    message_id = event.id

    # STEP 1: CHECK PERSISTENT MESSAGE HISTORY
    previous_message = get_processed_message(
        chat_id,
        message_id
    )

    if previous_message == message:
        print("[DATABASE] Message already processed. Skipping.")
        return True

    is_edit = previous_message is not None

    if is_edit:
        print("[EDIT] Previously processed message has changed.")

    print("\n" + "=" * 60)
    print(
        "[TDS BOT] Message edited"
        if is_edit or edited
        else "[TDS BOT] New message received"
    )
    print("Message ID:", message_id)
    print("-" * 60)
    print(message)

    # Save only after successful processing.
    def mark_processed():
        save_processed_message(
            chat_id,
            message_id,
            message
        )

        seen_messages[(chat_id, message_id)] = message

    # STEP 2: MANUAL TASK PROTECTION
    if is_manual_message(message):
        print("[SAFETY] Participation Guess detected.")
        print("[AGENT] Leaving this task for the user.")

        mark_processed()
        return True

    # STEP 3: KNOWN STATUS FILTER
    if is_known_status_message(message):
        print("[FILTER] Known status message. Skipping Gemini.")

        mark_processed()
        return True

    try:
        # STEP 4: CLASSIFY

        # DETERMINISTIC TDS AGENT HASH CHALLENGE
        challenge = re.search(
            r"Write this exact line to a file without a newline:\s*\r?\n"
            r"([^\r\n]+)",
            message,
            re.IGNORECASE
        )

        is_agent_test = (
            challenge
            and re.search(r"\bAgent test\b", message, re.IGNORECASE)
            and re.search(r"git hash-object", message, re.IGNORECASE)
            and re.search(r"/test_agent\s+HASH", message, re.IGNORECASE)
        )

        if is_agent_test:
            try:
                from task_tools import write_file, git_blob_hash
                import hashlib

                exact_text = challenge.group(1)

                # Deadline is based on Telegram's original message time,
                # not the time the agent happens to recover it.
                posted_at = event.message.date
                if posted_at.tzinfo is None:
                    posted_at = posted_at.replace(tzinfo=timezone.utc)

                deadline = (
                    posted_at + timedelta(minutes=10)
                ).astimezone(
                    ZoneInfo("Asia/Kolkata")
                ).strftime("%d %b, %I:%M %p IST")

                task = {
                    "task_id": "test_agent",
                    "category": "actionable_task",
                    "task_type": "git",
                    "title": "TDS Agent test - Git hash",
                    "original_message": message,
                    "submission_command": "/test_agent HASH",
                    "answer_format": "HASH",
                    "deadline": deadline,
                    "requires_reply": False
                }

                save_task(task, chat_id, message_id)

                # Exact UTF-8 bytes; no newline is appended.
                write_file("test_agent", "answer.txt", exact_text)
                actual_hash = git_blob_hash(
                    "test_agent", "answer.txt"
                )

                expected_hash = hashlib.sha1(
                    b"blob "
                    + str(len(exact_text.encode("utf-8"))).encode("ascii")
                    + b"\0"
                    + exact_text.encode("utf-8")
                ).hexdigest()

                if actual_hash != expected_hash:
                    raise ValueError("Independent Git hash check failed.")

                if not re.fullmatch(r"[a-f0-9]{40}", actual_hash):
                    raise ValueError("Invalid Git SHA-1 hash.")

                if not update_task_status(
                    "test_agent", chat_id, message_id,
                    "executed", answer=actual_hash
                ):
                    raise RuntimeError("Could not update task execution state.")

                if not update_task_validation(
                    "test_agent",
                    chat_id,
                    message_id,
                    "validated",
                    evidence=(
                        "Exact UTF-8 bytes written without newline; "
                        "Git blob hash independently verified."
                    ),
                    submission_ready=True
                ):
                    raise RuntimeError("Could not persist validation state.")

                print("[AGENT TEST] Exact file written.")
                print("[AGENT TEST] Independent Git hash verified:", actual_hash)

                if ENABLE_AUTOMATIC_SUBMISSION:
                    await submit_task_answer(
                        task, actual_hash, chat_id, message_id
                    )
                else:
                    print(
                        "[AGENT TEST] Validated. Automatic submission "
                        "is disabled; no Telegram answer sent."
                    )

                mark_processed()
                return True

            except Exception as error:
                print("[AGENT TEST ERROR]", error)
                print("[RECOVERY] Message left available for retry.")
                return False

        print("\n[CLASSIFICATION] Checking supported task patterns...")

        result = detect_supported_git_task(message)

        if result:
            print("[CLASSIFICATION] Git task identified deterministically.")

        else:
            print("[LLM] Classifying message...")
            result = await classify_message(message)

        category = result["category"]

        print("[CLASSIFICATION] Category:", category)
        print("[CLASSIFICATION] Task type:", result.get("task_type"))

        # STEP 5: MANUAL TASK PROTECTION
        if is_manual_task(result, message):
            print("[SAFETY] Manual task. Leaving it to the user.")
            mark_processed()
            return True

        # STEP 6: IGNORE NON-TASK MESSAGES
        if category in {"status_update", "irrelevant"}:
            print("[AGENT] No technical task to process.")
            mark_processed()
            return True

        if category != "actionable_task":
            print("[AGENT] Unknown category. Skipping.")
            mark_processed()
            return True

        # STEP 7: PREPARE TASK
        task = prepare_task(result, message)

        if not task["task_id"]:
            print("[REVIEW REQUIRED] Task has no task ID.")
            mark_processed()
            return True

        # STEP 8: SAVE BEFORE ANY EXPENSIVE EXECUTION
        saved = save_task(
            task,
            chat_id=chat_id,
            message_id=message_id
        )

        if not saved:

            print("[DATABASE] Task record already exists.")

            if is_edit:
                update_task_status(
                    task["task_id"],
                    chat_id,
                    message_id,
                    "review_required"
                )

            mark_processed()
            return True

        update_task_status(
            task["task_id"],
            chat_id,
            message_id,
            "understood"
        )

        print("[DATABASE] Task safely saved.")
        print("[DATABASE] Task ID:", task["task_id"])
        print("[DATABASE] Task type:", task["task_type"])

        # The background worker will execute it.
        mark_processed()

        print("[AGENT] Task queued for execution.")
        print("=" * 60)

        return True

    except Exception as error:

        print("\n[PROCESSING ERROR]", error)
        print("[RECOVERY] Message will be retried.")
        print("=" * 60)

        # Do not save the new message version.
        return False

async def handle_message(event, edited=False):

    message = event.raw_text or ""

    if not message.strip():
        return

    chat = await event.get_chat()
    sender = await event.get_sender()

    sender_username = (
        getattr(sender, "username", "") or ""
    ).lower()

    chat_title = (
        getattr(chat, "title", "") or ""
    ).lower()

    # TDS BOT
    if sender_username == BOT_USERNAME:

        async with message_processing_lock:

            await handle_bot_message(event, edited)

        return

    # TDS GROUP
    if event.is_group and chat_title == GROUP_NAME:

        print("\n[TDSp2 GROUP]")

        print(
            "Message edited"
            if edited
            else "New message"
        )

        print(
            "Sender:",
            getattr(sender, "first_name", "Unknown")
        )

        print(message)


async def register_handlers():

    @client.on(events.NewMessage(incoming=True))
    async def new_message_handler(event):
        await handle_message(event)

    @client.on(events.MessageEdited(incoming=True))
    async def edited_message_handler(event):
        await handle_message(event, edited=True)


async def recover_missed_messages():

    async with recovery_lock:

        print("\n" + "=" * 60)
        print("[RECOVERY] Starting Telegram history scan.")
        print("=" * 60)

        try:

            bot_entity = await client.get_entity(BOT_USERNAME)

            chat_id = bot_entity.id

            last_message_id = get_last_scanned_message_id(chat_id)

            print("[RECOVERY] Last scanned message ID:", last_message_id)

            messages = []

            if last_message_id == 0:

                print("[RECOVERY] First scan. Loading latest 100 messages.")

                async for message in client.iter_messages(
                    bot_entity,
                    limit=100
                ):
                    messages.append(message)

                messages.reverse()

            else:

                print("[RECOVERY] Loading messages after saved cursor.")

                async for message in client.iter_messages(
                    bot_entity,
                    min_id=last_message_id,
                    reverse=True
                ):
                    messages.append(message)

            print("[RECOVERY] Messages found:", len(messages))

            for message in messages:

                if not message.raw_text:

                    update_last_scanned_message_id(
                        chat_id,
                        message.id
                    )

                    continue

                print(
                    "\n[RECOVERY] Processing message:",
                    message.id
                )

                async with message_processing_lock:

                    processed = await handle_bot_message(message)

                if not processed:

                    print(
                        "[RECOVERY] Processing failed at message:",
                        message.id
                    )

                    print(
                        "[RECOVERY] Cursor not advanced."
                    )

                    break

                update_last_scanned_message_id(
                    chat_id,
                    message.id
                )

            print("\n[RECOVERY] History scan completed.")

        except Exception as error:

            print("\n[RECOVERY ERROR]", error)

        print("=" * 60)




async def recover_recent_edits():
    print("\n[EDIT RECOVERY] Checking recent message history...")

    try:
        bot_entity = await client.get_entity(BOT_USERNAME)

        async with message_processing_lock:
            async for message in client.iter_messages(bot_entity, limit=50):
                if not message.raw_text:
                    continue

                chat_id = message.chat_id
                message_id = message.id

                previous_message = get_processed_message(
                    chat_id, message_id
                )

                # This message was already processed before persistent
                # edit tracking was introduced. Save its current text
                # as the baseline for detecting future edits.
                if previous_message is None:
                    last_scanned_id = get_last_scanned_message_id(chat_id)

                    if message_id <= last_scanned_id:
                        save_processed_message(
                            chat_id, message_id, message.raw_text
                        )
                        print(
                            f"[EDIT RECOVERY] Baseline saved for "
                            f"message {message_id}."
                        )

                    continue

                # No change since the last recorded version.
                if previous_message == message.raw_text:
                    continue

                print(
                    f"[EDIT RECOVERY] Changed message detected: "
                    f"{message_id}"
                )

                processed = await handle_bot_message(
                    message, edited=True
                )

                if not processed:
                    print(
                        "[EDIT RECOVERY] Processing failed. "
                        "Will retry during the next scan."
                    )

        print("[EDIT RECOVERY] Scan completed.")

    except Exception as error:
        print("\n[EDIT RECOVERY ERROR]", error)

async def process_pending_tasks():

    if not ENABLE_AUTOMATIC_EXECUTION and not ENABLE_AUTOMATIC_SUBMISSION:
        return

    async with pending_task_lock:

        tasks = get_all_tasks()

        for record in tasks:

            task = {
                "task_id": record["task_id"],
                "title": record.get("title"),
                "original_message": record.get("instructions") or "",
                "submission_command": record.get("submission_command"),
                "answer_format": record.get("answer_format"),
                "category": record.get("category"),
                "task_type": record.get("task_type"),
                "requires_reply": bool(record.get("requires_reply")),
                "deadline": record.get("deadline"),
            }

            task_id = record["task_id"]
            chat_id = record["chat_id"]
            message_id = record["message_id"]
            status = record["status"]

            # Never execute or submit expired/unknown-deadline tasks.
            deadline_state = get_deadline_state(
                record.get("deadline")
            )

            if deadline_state != "future":

                print(
                    "[PENDING WORKER] Skipping task:",
                    task_id,
                    "| Deadline:",
                    deadline_state
                )

                if status in {"detected", "understood"}:
                    update_task_status(
                        task_id,
                        chat_id,
                        message_id,
                        "review_required"
                    )

                continue

            # Never let a manual task enter the execution pipeline.
            if is_manual_task(task, task["original_message"]):
                continue

            # Execute saved tasks, including tasks recovered after restart.
            if (
                ENABLE_AUTOMATIC_EXECUTION
                and status in {"detected", "understood"}
                and record.get("category") == "actionable_task"
            ):

                print("\n[PENDING WORKER] Executing:", task_id)

                try:
                    result = await execute_routed_task(
                        task,
                        chat_id,
                        message_id
                    )

                    print("[PENDING WORKER] Result:", result)

                    if (
                        ENABLE_AUTOMATIC_SUBMISSION
                        and result.get("success")
                        and result.get("validation_status") == "validated"
                        and result.get("submission_ready") is True
                    ):

                        await submit_task_answer(
                            task,
                            result.get("answer"),
                            chat_id,
                            message_id
                        )

                except Exception as error:
                    print(
                        "[PENDING WORKER] Execution error:",
                        task_id,
                        error
                    )

            # Also recover validated tasks that were executed earlier
            # but have not yet been submitted.
            elif (
                ENABLE_AUTOMATIC_SUBMISSION
                and status == "executed"
                and record.get("validation_status") == "validated"
                and record.get("submission_ready") == 1
                and record.get("submission_status") == "not_submitted"
            ):

                print("\n[PENDING WORKER] Submitting validated task:", task_id)

                try:
                    await submit_task_answer(
                        task,
                        record.get("answer"),
                        chat_id,
                        message_id
                    )

                except Exception as error:
                    print(
                        "[PENDING WORKER] Submission error:",
                        task_id,
                        error
                    )


async def pending_task_loop():

    print("[PENDING WORKER] Started.")

    while True:

        try:
            await process_pending_tasks()

        except Exception as error:
            print("[PENDING WORKER ERROR]", error)

        await asyncio.sleep(5)

async def recovery_loop():

    print("[RECOVERY] Periodic recovery enabled.")

    while True:

        await asyncio.sleep(60)

        try:
            print("\n[RECOVERY] Running scheduled history scan...")

            await recover_missed_messages()
            await recover_recent_edits()

        except Exception as error:
            print("[RECOVERY ERROR]", error)


async def start_telegram():

    print("Initializing database...")

    initialize_database()

    uncertain = recover_uncertain_submissions()

    if uncertain:
        print(
            f"[RECOVERY] {uncertain} uncertain submissions "
            "require manual Telegram verification."
        )

    print("\nConnecting to Telegram...")

    await client.start()

    me = await client.get_me()

    print("\nTelegram connection successful!")
    print("Logged in as:", me.first_name)
    print("Monitoring bot:", BOT_USERNAME)
    print("Monitoring group:", GROUP_NAME)

    print("\n[AGENT] Message classification enabled.")
    print("[AGENT] Manual task protection enabled.")
    print("[AGENT] Gemini task understanding enabled.")
    print(
    "[AGENT] Automatic execution:",
    "ENABLED" if ENABLE_AUTOMATIC_EXECUTION else "DISABLED"
)

    print(
    "[AGENT] Automatic submissions:",
    "ENABLED" if ENABLE_AUTOMATIC_SUBMISSION else "DISABLED"
)

    await register_handlers()

    # Initial recovery
    await recover_missed_messages()

    # Periodic recovery every 60 seconds
    asyncio.create_task(recovery_loop())
    asyncio.create_task(pending_task_loop())

    await client.run_until_disconnected()


def detect_supported_git_task(message):

    command_match = re.search(
        r"(?m)^\s*(/answer\s+([A-Za-z0-9_-]+)\s+([A-Za-z0-9_<>{}-]+))\s*$",
        message
    )

    git_task = re.search(
        r"\b(git repository|git blob hash|commit it|"
        r"git commit|temporary git)\b",
        message,
        re.IGNORECASE
    )

    if not command_match or not git_task:
        return None

    return {
        "category": "actionable_task",
        "task_type": "git",
        "title": message.splitlines()[0][:160],
        "task_id": command_match.group(2),
        "submission_command": command_match.group(1).strip(),
        "answer_format": command_match.group(3),
        "requires_reply": bool(re.search(
            r"reply to this message to submit",
            message,
            re.IGNORECASE
        )),
        "reason": "Recognized supported Git task format."
    }
