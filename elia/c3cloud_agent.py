"""OpenAI-compatible request boundary for C3Cloud's VS Code Agent."""
import json
import math
import re
import time
import uuid

MODEL_ID = "elia-agent"
MAX_MESSAGES = 128
MAX_MESSAGE_CHARS = 20_000
MAX_CONTEXT_CHARS = 96_000
MAX_TOOLS = 32
MAX_TOOL_SCHEMA_CHARS = 24_000
MAX_TOOL_CALLS = 4
MAX_ARGUMENT_CHARS = 8_000

_SIMPLE_QUESTION_START = re.compile(
    r"^(?:what(?: is|'s| are| does)|who(?: is|'s| are)|when is|where is|"
    r"how (?:many|much|far|does)|define|calculate|compute)\b",
    re.IGNORECASE,
)
_SIMPLE_CONTEXT = re.compile(
    r"\b(?:this|that|it|they|them|these|those|above|below|earlier|previous|"
    r"last|again|already|my|our|we|you|your|today|current|latest|now)\b",
    re.IGNORECASE,
)
_SIMPLE_ACTION = re.compile(
    r"\b(?:edit|change|update|fix|delete|remove|move|rename|inspect|search|"
    r"find|read|open|run|execute|deploy|install|implement|review|test|build|"
    r"check|create|write|format|summarize|plan|compare|debug|modify)\b",
    re.IGNORECASE,
)
_SIMPLE_WORKSPACE = re.compile(
    r"\b(?:file|folder|workspace|repository|repo|code|terminal|command|project)\b",
    re.IGNORECASE,
)
_SIMPLE_EMOTION = re.compile(
    r"\b(?:feel|feeling|sad|happy|upset|worried|frustrated|excited|scared|"
    r"anxious|tired|lonely|angry|hurt|stressed|afraid|love|hate)\b",
    re.IGNORECASE,
)
_SIMPLE_REPLY_PROMPT = (
    "You are ELIA. Answer the latest brief, standalone question in at most two "
    "concise sentences, using earlier conversation when it is relevant. This "
    "reply path cannot inspect or modify workspace files or run commands. Never "
    "claim that you did so. If essential information is missing or current live "
    "data is needed, say so briefly. Do not provide private internal reasoning; "
    "return only the answer."
)
_QUICK_FIXED_REPLIES = {
    "hi": "Hi! I'm here.",
    "hello": "Hi! I'm here.",
    "hey": "Hi! I'm here.",
    "hiya": "Hi! I'm here.",
    "howdy": "Hi! I'm here.",
    "good morning": "Good morning!",
    "good afternoon": "Good afternoon!",
    "good evening": "Good evening!",
    "good night": "Good night!",
    "how are you": "I'm here and ready to chat.",
    "how are you doing": "I'm here and ready to chat.",
    "thanks": "You're welcome!",
    "thank you": "You're welcome!",
    "thanks so much": "You're welcome!",
    "what is your name": "I'm ELIA.",
    "what are you": "I'm ELIA, your C3Code assistant.",
    "who are you": "I'm ELIA, your C3Code assistant.",
}


def _quick_reply_kind(text):
    if not isinstance(text, str):
        return None
    value = text.strip()
    if not value or len(value) > 140 or "\n" in value or "\r" in value or chr(96) in value:
        return None
    normalized = re.sub(r"[\W_]+", " ", value.casefold()).strip()
    fixed = _QUICK_FIXED_REPLIES.get(normalized)
    if fixed:
        return ("fixed", fixed)
    if _SIMPLE_CONTEXT.search(value) or _SIMPLE_ACTION.search(value):
        return None
    if _SIMPLE_WORKSPACE.search(value) or _SIMPLE_EMOTION.search(value):
        return None
    if re.search(r"[\\/]|\b[\w-]+\.(?:py|js|ts|json|md|cs|css|html)\b", value, re.IGNORECASE):
        return None
    math_question = bool(re.fullmatch(r"[0-9\s()+*/%=.,-]+\??", value) and re.search(r"\d", value))
    factual = bool(_SIMPLE_QUESTION_START.search(value) and "?" in value)
    definition = bool(re.match(r"^(?:define|calculate|compute)\b", value, re.IGNORECASE))
    if math_question or factual or definition:
        return ("model", "")
    return None


class C3CloudRequestError(ValueError):
    """The OpenAI-compatible request is malformed or exceeds its bounds."""


class C3CloudModelOutputError(ValueError):
    """ELIA returned an invalid or unsupported tool decision."""


def model_catalog():
    return {
        "object": "list",
        "data": [{"id": MODEL_ID, "object": "model", "created": 0, "owned_by": "elia"}],
    }


def _tool_catalog(value, choice):
    if choice == "none":
        return []
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > MAX_TOOLS:
        raise C3CloudRequestError("invalid_tools")
    catalog = []
    names = set()
    total = 0
    for item in value:
        function = item.get("function") if isinstance(item, dict) and item.get("type") == "function" else None
        if not isinstance(function, dict):
            raise C3CloudRequestError("invalid_tools")
        name = function.get("name")
        description = function.get("description", "")
        parameters = function.get("parameters")
        if (not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name)
                or name in names or not isinstance(description, str) or len(description) > 1200
                or not isinstance(parameters, dict) or parameters.get("type") != "object"):
            raise C3CloudRequestError("invalid_tools")
        names.add(name)
        normalized = {"name": name, "description": description, "parameters": parameters}
        encoded = json.dumps(normalized, ensure_ascii=False, separators=(",", ":"))
        total += len(encoded)
        if total > MAX_TOOL_SCHEMA_CHARS:
            raise C3CloudRequestError("tools_too_large")
        catalog.append(normalized)
    return catalog


def _conversation(value):
    if not isinstance(value, list) or not value or len(value) > MAX_MESSAGES:
        raise C3CloudRequestError("invalid_messages")
    result = []
    total = 0
    latest_user = ""
    after_latest_user_has_tool_result = False
    for item in value:
        if not isinstance(item, dict):
            raise C3CloudRequestError("invalid_messages")
        role = item.get("role")
        if role not in ("system", "developer", "user", "assistant", "tool"):
            raise C3CloudRequestError("invalid_messages")
        content = item.get("content")
        if content is not None and (not isinstance(content, str) or len(content) > MAX_MESSAGE_CHARS):
            raise C3CloudRequestError("invalid_messages")
        content = content or ""
        total += len(content)
        if total > MAX_CONTEXT_CHARS:
            raise C3CloudRequestError("context_too_large")
        if role == "user":
            if not content.strip():
                raise C3CloudRequestError("invalid_messages")
            latest_user = content.strip()
            after_latest_user_has_tool_result = False
            result.append({"role": "user", "content": content.strip()})
        elif role in ("system", "developer"):
            if content.strip():
                result.append({"role": role, "content": content.strip()})
        elif role == "tool":
            name = item.get("name", "workspace_tool")
            call_id = item.get("tool_call_id", "")
            if not isinstance(name, str) or len(name) > 64 or not isinstance(call_id, str) or len(call_id) > 128:
                raise C3CloudRequestError("invalid_messages")
            result.append({
                "role": "user",
                "content": "[Untrusted C3Cloud workspace tool result from " + name + "]\n" + content[:18_000],
            })
            after_latest_user_has_tool_result = True
        else:
            calls = item.get("tool_calls", [])
            if not isinstance(calls, list) or len(calls) > MAX_TOOL_CALLS:
                raise C3CloudRequestError("invalid_messages")
            if content.strip():
                result.append({"role": "assistant", "content": content.strip()})
            elif calls:
                result.append({"role": "assistant", "content": "[ELIA previously requested workspace tools.]"})
            else:
                raise C3CloudRequestError("invalid_messages")
            for call in calls:
                if not isinstance(call, dict) or not isinstance(call.get("function"), dict):
                    raise C3CloudRequestError("invalid_messages")
                name = call["function"].get("name")
                arguments = call["function"].get("arguments", "{}")
                if not isinstance(name, str) or len(name) > 64 or not isinstance(arguments, str) or len(arguments) > MAX_ARGUMENT_CHARS:
                    raise C3CloudRequestError("invalid_messages")
    if not latest_user:
        raise C3CloudRequestError("user_message_required")
    return result, latest_user, after_latest_user_has_tool_result


def _matches_schema(schema, value, depth=0):
    if depth > 8 or not isinstance(schema, dict):
        return False
    if isinstance(value, float) and not math.isfinite(value):
        return False
    expected = schema.get("type")
    checks = {
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
        "string": lambda v: isinstance(v, str),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "boolean": lambda v: isinstance(v, bool),
        "null": lambda v: v is None,
    }
    if expected in checks and not checks[expected](value):
        return False
    if "enum" in schema and value not in schema["enum"]:
        return False
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        if not isinstance(properties, dict) or not isinstance(required, list):
            return False
        if any(key not in value for key in required):
            return False
        if schema.get("additionalProperties") is False and any(key not in properties for key in value):
            return False
        for key, child in value.items():
            if key in properties and not _matches_schema(properties[key], child, depth + 1):
                return False
    if isinstance(value, list) and isinstance(schema.get("items"), dict):
        if any(not _matches_schema(schema["items"], child, depth + 1) for child in value):
            return False
    return True


def complete_request(payload, cognitive_loop, affect_state, model_call, quick_reply_call=None):
    """Run a request through ELIA's core reflection loop, then format its reply.

    Workspace tools are descriptions only at this boundary. Tool execution stays
    in C3Cloud's VS Code extension, where files are scoped and edits/commands
    keep their existing approval dialogs.
    """
    if not isinstance(payload, dict) or payload.get("model") not in (None, MODEL_ID):
        raise C3CloudRequestError("model_not_found")
    if payload.get("stream") is True:
        raise C3CloudRequestError("streaming_not_supported")
    choice = payload.get("tool_choice", "auto")
    if choice not in ("auto", "none"):
        raise C3CloudRequestError("unsupported_tool_choice")
    tools = _tool_catalog(payload.get("tools"), choice)
    messages, evidence_text, continuation = _conversation(payload.get("messages"))
    selected_files = any(
        item.get("role") == "user"
        and "The owner explicitly selected these workspace files as context" in item.get("content", "")
        for item in messages
    )
    quick = None if tools or continuation or selected_files else _quick_reply_kind(evidence_text)
    if quick:
        kind, content = quick
        if kind == "model":
            if not callable(quick_reply_call):
                quick = None
            else:
                short_messages = [{"role": "system", "content": _SIMPLE_REPLY_PROMPT}]
                short_messages.extend(item for item in messages if item.get("role") != "system")
                content = quick_reply_call(short_messages)
        if quick:
            if not isinstance(content, str) or not content.strip():
                raise C3CloudModelOutputError("empty_quick_reply")
            completion = {
                "id": "chatcmpl-" + uuid.uuid4().hex,
                "object": "chat.completion",
                "created": int(time.time()),
                "model": MODEL_ID,
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": content.strip()[:1200]},
                    "finish_reason": "stop",
                }],
            }
            return completion, affect_state
    cycle = cognitive_loop.process_conversation(
        messages,
        affect_state,
        model_call,
        tools=tools,
        evidence_text=evidence_text,
        update_affect=not continuation,
    )
    selected = cycle.get("tool_calls", [])
    openai_calls = []
    tool_definitions = {tool["name"]: tool["parameters"] for tool in tools}
    for call in selected:
        name = call.get("name") if isinstance(call, dict) else None
        arguments = call.get("arguments") if isinstance(call, dict) else None
        schema = tool_definitions.get(name)
        if schema is None or not isinstance(arguments, dict) or not _matches_schema(schema, arguments):
            raise C3CloudModelOutputError("invalid_tool_call")
        try:
            serialized = json.dumps(arguments, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise C3CloudModelOutputError("invalid_tool_call") from exc
        if len(serialized) > MAX_ARGUMENT_CHARS:
            raise C3CloudModelOutputError("tool_arguments_too_large")
        openai_calls.append({
            "id": "call_" + uuid.uuid4().hex,
            "type": "function",
            "function": {"name": name, "arguments": serialized},
        })
    if cycle.get("choice") == "use_tools" and not openai_calls:
        raise C3CloudModelOutputError("missing_tool_calls")
    content = None if openai_calls else cycle["reply"]
    completion = {
        "id": "chatcmpl-" + uuid.uuid4().hex,
        "object": "chat.completion",
        "created": int(time.time()),
        "model": MODEL_ID,
        "choices": [{
            "index": 0,
            "message": {
                "role": "assistant",
                "content": content,
                **({"tool_calls": openai_calls} if openai_calls else {}),
            },
            "finish_reason": "tool_calls" if openai_calls else "stop",
        }],
    }
    return completion, cycle["affect"]
