import os
from dataclasses import replace
from pathlib import Path
from dotenv import load_dotenv
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
    ThinkingBlock,
    ClaudeSDKClient
)

ROOT = Path.cwd()
load_dotenv(ROOT / ".env")
API_KEY = os.environ.get("DEEPSEEK_API_KEY", "").strip()
if not API_KEY:
    raise SystemExit("缺少 DEEPSEEK_API_KEY：请在当前工作区的 .env 中配置。")
MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-flash").strip()
# 避免本机已有的 Anthropic 官方配置干扰 DeepSeek 认证。
for key in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL"):
    os.environ.pop(key, None)

# 配置大模型参数
DEEPSEEK_ENV = {
    "ANTHROPIC_BASE_URL": "https://api.deepseek.com/anthropic",
    "ANTHROPIC_AUTH_TOKEN": API_KEY,
    # 让 Claude Code 内部的辅助模型调用、子代理也走 DeepSeek。
    "ANTHROPIC_DEFAULT_OPUS_MODEL": MODEL,
    "ANTHROPIC_DEFAULT_SONNET_MODEL": MODEL,
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": MODEL,
    "CLAUDE_CODE_SUBAGENT_MODEL": MODEL,
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
    # 默认的用户目录 ~/.claude 在当前运行环境里不可写（会 EPERM，导致 transcript 不落盘）。
    # 改到工作区内的可写目录，会话才能保存并能用 resume 恢复。
    "CLAUDE_CONFIG_DIR": str(ROOT / ".claude-local"),
}

# 配置Agent运行参数
def build_options() -> ClaudeAgentOptions:
    return ClaudeAgentOptions(
        model=MODEL,
        cwd=str(ROOT),
        env=DEEPSEEK_ENV,
        setting_sources=[],
        system_prompt="你是一个 AI 助手，帮助用户完成任务。",
        # tools 限制真正开放的内置工具；allowed_tools 让这些工具无需人工确认。
        tools=["Read", "Glob", "Grep"],
        allowed_tools=["Read", "Glob", "Grep"],
        max_turns=10,
    )


async def run_turn(prompt: str, session_id: str | None) -> str | None:
    options = build_options()
    new_session_id = session_id

    # 有旧会话就恢复；没有就是全新会话
    if session_id:
        options = replace(options, resume=session_id)

    async with ClaudeSDKClient(options=options) as client:
        await client.query(prompt)
        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        print(f"[assistant-text] {block.text}")
                    elif isinstance(block, ToolUseBlock):
                        print(f"[assistant-tool] {block.id} {block.name}({block.input})")
                    elif isinstance(block, ThinkingBlock):
                        print(f"[assistant-thinking] {block.thinking}")
                    else:
                        print(f"[assistant-unknown] {block}")
            elif isinstance(message, ResultMessage):
                print(f"[result] {message.result}")
                new_session_id = message.session_id
                if message.is_error:
                    print(message.result or message.errors)

    return new_session_id
