import subprocess

from config import LLM_TIMEOUT_SECONDS, MODEL, OPENCODE_BIN


class LLMError(Exception):
    """Raised when the OpenCode model call fails."""


def ask_big_pickle(prompt: str) -> str:
    """
    Send a prompt to Big Pickle through the OpenCode CLI.

    Returns the model response as plain text.
    Raises LLMError if OpenCode is missing, times out, or returns an error.
    """
    command = [
        OPENCODE_BIN,
        "run",
        "--model",
        MODEL,
        prompt,
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=LLM_TIMEOUT_SECONDS,
        )
    except FileNotFoundError as exc:
        raise LLMError(
            "The 'opencode' command was not found. Set OPENCODE_BIN to the "
            "full path of opencode.exe and try again."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise LLMError(
            f"Big Pickle did not respond within {LLM_TIMEOUT_SECONDS} seconds."
        ) from exc

    if result.returncode != 0:
        error_message = (result.stderr or "").strip() or "Unknown OpenCode error."
        raise LLMError(f"OpenCode returned an error:\n{error_message}")

    response = (result.stdout or "").strip()

    if not response:
        raise LLMError("OpenCode returned an empty response.")

    return response


if __name__ == "__main__":
    test_prompt = (
        "You are a helpful assistant. Reply in one short sentence confirming "
        "that the Big Pickle connection is working."
    )

    try:
        print("Sending test prompt to Big Pickle...\n")
        answer = ask_big_pickle(test_prompt)
        print("Response:\n")
        print(answer)
    except LLMError as exc:
        print(f"Connection failed:\n{exc}")
