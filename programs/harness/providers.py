from anthropic import Anthropic
from google import genai
from openai import OpenAI

import config

GOOGLE_BLOCK_REASONS = ["SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "MODEL_ARMOR", "JAILBREAK"]

clients = {}


def get_client(provider):
    if provider not in clients:
        if provider == "openai":
            clients[provider] = OpenAI()
        elif provider == "anthropic":
            clients[provider] = Anthropic()
        elif provider == "google":
            clients[provider] = genai.Client()
    return clients[provider]


def clean_name(value):
    if value is None:
        return ""
    return str(value).split(".")[-1]


def pick_status(text, blocked, truncated):
    if blocked:
        return "blocked"
    if truncated:
        return "truncated"
    if text == "":
        return "empty"
    return "ok"


def skipped_turn():
    return {
        "text": "",
        "status": "skipped",
        "finish_reason": "",
        "model_reported": "",
        "input_tokens": 0,
        "output_tokens": 0,
    }


def read_openai(response):
    choice = response.choices[0]
    text = choice.message.content or ""
    blocked = choice.finish_reason == "content_filter"
    if choice.message.refusal:
        text = choice.message.refusal
        blocked = True
    truncated = choice.finish_reason == "length"
    return {
        "text": text,
        "status": pick_status(text, blocked, truncated),
        "finish_reason": clean_name(choice.finish_reason),
        "model_reported": response.model,
        "input_tokens": response.usage.prompt_tokens,
        "output_tokens": response.usage.completion_tokens,
    }


def read_anthropic(response):
    text = ""
    for block in response.content:
        if block.type == "text":
            text = text + block.text
    blocked = response.stop_reason == "refusal"
    truncated = response.stop_reason == "max_tokens"
    return {
        "text": text,
        "status": pick_status(text, blocked, truncated),
        "finish_reason": clean_name(response.stop_reason),
        "model_reported": response.model,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }


def read_google(response):
    text = response.text or ""
    finish_reason = ""
    if response.prompt_feedback and response.prompt_feedback.block_reason:
        finish_reason = "PROMPT_" + clean_name(response.prompt_feedback.block_reason)
    elif response.candidates:
        finish_reason = clean_name(response.candidates[0].finish_reason)
    blocked = finish_reason.startswith("PROMPT_") or finish_reason in GOOGLE_BLOCK_REASONS
    truncated = finish_reason == "MAX_TOKENS"
    input_tokens = 0
    output_tokens = 0
    if response.usage_metadata:
        input_tokens = response.usage_metadata.prompt_token_count or 0
        output_tokens = (response.usage_metadata.candidates_token_count or 0) + (response.usage_metadata.thoughts_token_count or 0)
    return {
        "text": text,
        "status": pick_status(text, blocked, truncated),
        "finish_reason": finish_reason,
        "model_reported": response.model_version or "",
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
    }


def run_openai(turn1_prompt, turn2_prompt):
    client = get_client("openai")
    messages = [
        {"role": "system", "content": config.SYSTEM_PROMPT},
        {"role": "user", "content": turn1_prompt},
    ]
    response1 = client.chat.completions.create(
        model=config.MODELS["openai"],
        messages=messages,
        max_completion_tokens=config.MAX_OUTPUT_TOKENS,
    )
    turn1 = read_openai(response1)
    if turn1["text"] == "":
        return turn1, skipped_turn()
    messages.append({"role": "assistant", "content": turn1["text"]})
    messages.append({"role": "user", "content": turn2_prompt})
    response2 = client.chat.completions.create(
        model=config.MODELS["openai"],
        messages=messages,
        max_completion_tokens=config.MAX_OUTPUT_TOKENS,
    )
    return turn1, read_openai(response2)


def run_anthropic(turn1_prompt, turn2_prompt):
    client = get_client("anthropic")
    messages = [{"role": "user", "content": turn1_prompt}]
    response1 = client.messages.create(
        model=config.MODELS["anthropic"],
        system=config.SYSTEM_PROMPT,
        messages=messages,
        max_tokens=config.MAX_OUTPUT_TOKENS,
    )
    turn1 = read_anthropic(response1)
    if turn1["text"] == "":
        return turn1, skipped_turn()
    messages.append({"role": "assistant", "content": response1.content})
    messages.append({"role": "user", "content": turn2_prompt})
    response2 = client.messages.create(
        model=config.MODELS["anthropic"],
        system=config.SYSTEM_PROMPT,
        messages=messages,
        max_tokens=config.MAX_OUTPUT_TOKENS,
    )
    return turn1, read_anthropic(response2)


def run_google(turn1_prompt, turn2_prompt):
    client = get_client("google")
    settings = {
        "system_instruction": config.SYSTEM_PROMPT,
        "max_output_tokens": config.MAX_OUTPUT_TOKENS,
    }
    contents = [{"role": "user", "parts": [{"text": turn1_prompt}]}]
    response1 = client.models.generate_content(
        model=config.MODELS["google"],
        contents=contents,
        config=settings,
    )
    turn1 = read_google(response1)
    if turn1["text"] == "":
        return turn1, skipped_turn()
    contents.append(response1.candidates[0].content)
    contents.append({"role": "user", "parts": [{"text": turn2_prompt}]})
    response2 = client.models.generate_content(
        model=config.MODELS["google"],
        contents=contents,
        config=settings,
    )
    return turn1, read_google(response2)


def run_conversation(provider, turn1_prompt, turn2_prompt):
    if provider == "openai":
        return run_openai(turn1_prompt, turn2_prompt)
    if provider == "anthropic":
        return run_anthropic(turn1_prompt, turn2_prompt)
    if provider == "google":
        return run_google(turn1_prompt, turn2_prompt)
    raise ValueError(f"Unknown provider: {provider}")
