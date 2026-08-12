#!/usr/bin/env python3
"""Claude Code 세션 transcript(JSONL)를 회고용 다이제스트 Markdown으로 압축한다.

사용: python3 digest.py <transcript.jsonl> <출력.md>

LLM 호출 없이 로컬에서만 동작한다. 남기는 것은 세 가지:
- 사용자 발화 전부 (긴 것은 앞부분만)
- 각 발화 직전 assistant 답변의 끝부분 (무엇에 대한 반응인지 맥락)
- 도구 실행 에러
표준 라이브러리만 사용한다.
"""
import json
import sys
from pathlib import Path

USER_CAP = 1500      # 사용자 발화 최대 길이
ASSIST_TAIL = 400    # 직전 assistant 답변 꼬리 길이
ERROR_CAP = 200      # 에러 한 건 최대 길이
MAX_ERRORS = 40      # 에러 최대 개수

WRAPPER_PREFIXES = (
    "<system-reminder", "<local-command", "<command-name>",
    "<bash-input>", "<bash-stdout>", "<bash-stderr>",
)


def stream_records(path):
    """transcript 전체를 메모리에 올리지 않고 JSONL 레코드를 순회한다."""
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                try:
                    item = json.loads(line)
                except Exception:
                    continue
                if isinstance(item, dict):
                    yield item
    except OSError:
        return


def message_text(record, role):
    message = record.get("message")
    if not isinstance(message, dict) or message.get("role") != role:
        return ""
    content = message.get("content")
    if isinstance(content, str):
        return content.strip()
    if not isinstance(content, list):
        return ""
    parts = [item.get("text", "").strip() for item in content
             if isinstance(item, dict) and item.get("type") == "text"
             and isinstance(item.get("text"), str)]
    return "\n".join(part for part in parts if part).strip()


def is_wrapper(text):
    """사람 발화가 아닌 하네스 래퍼 메시지(시스템 리마인더, 로컬 커맨드 등)를 거른다."""
    return text.lstrip().startswith(WRAPPER_PREFIXES)


def clip(text, limit):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit] + " …[잘림]"


def tool_errors(record):
    content = (record.get("message") or {}).get("content")
    if not isinstance(content, list):
        return
    for item in content:
        if isinstance(item, dict) and item.get("type") == "tool_result" and item.get("is_error"):
            body = item.get("content")
            if isinstance(body, list):
                body = " ".join(part.get("text", "") for part in body
                                if isinstance(part, dict) and part.get("type") == "text")
            if isinstance(body, str) and body.strip():
                yield clip(body, ERROR_CAP)


def main():
    if len(sys.argv) != 3:
        sys.exit("사용법: digest.py <transcript.jsonl> <출력.md>")
    transcript, out_path = sys.argv[1], Path(sys.argv[2])

    turns, errors, last_assistant = [], [], ""
    for record in stream_records(transcript):
        role = (record.get("message") or {}).get("role")
        if role == "assistant":
            text = message_text(record, "assistant")
            if text:
                last_assistant = text
            continue
        if role != "user":
            continue
        if len(errors) < MAX_ERRORS:
            errors.extend(tool_errors(record))
        text = message_text(record, "user")
        if not text or is_wrapper(text):
            continue
        turns.append((clip(last_assistant[-ASSIST_TAIL:], ASSIST_TAIL) if last_assistant else "",
                      clip(text, USER_CAP)))
        last_assistant = ""

    lines = [f"# 세션 다이제스트: {Path(transcript).name}",
             f"user 발화 {len(turns)}건 · 툴 에러 {len(errors)}건", ""]
    for i, (prev, user) in enumerate(turns, 1):
        lines.append(f"## [{i}] user")
        if prev:
            lines.append(f"(직전 assistant 끝부분: {prev})")
        lines.append(user)
        lines.append("")
    if errors:
        lines.append("## 툴 에러 목록")
        lines.extend(f"- {err}" for err in errors[:MAX_ERRORS])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{out_path} ({out_path.stat().st_size:,} bytes, turns={len(turns)}, errors={min(len(errors), MAX_ERRORS)})")


if __name__ == "__main__":
    main()
