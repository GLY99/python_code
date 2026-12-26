# Claude Agent SDK + DeepSeek 最小 Agent

用 DeepSeek 的 Anthropic 兼容接口驱动 Claude Agent SDK。Agent 循环、工具执行和权限由 SDK 负责，模型推理由 DeepSeek 完成。

## 环境

- Python 虚拟环境：`C:\pyvenv\py_3.13.9_venv`（Python 3.13.9）
- `claude-agent-sdk==0.2.205`（wheel 自带 Claude Code 运行时，无需 Node.js）
- `python-dotenv==1.2.1`

依赖已经装好，无需重复安装。换机器时可用 `requirements.txt`：

```powershell
uv pip install --python C:\pyvenv\py_3.13.9_venv\Scripts\python.exe `
  -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
```

## 配置

工作区的 `.env` 中已有：

```dotenv
DEEPSEEK_API_KEY=sk-你的DeepSeek密钥
DEEPSEEK_MODEL=deepseek-flash
```

不要把真实密钥提交到版本库。

## 运行

```powershell
cd C:\mycode\python\python_code\ai_agent

& 'C:\pyvenv\py_3.13.9_venv\Scripts\python.exe' .\main.py
```

进入交互后输入任务即可，输入 `exit` 退出。`agent.py` 是 Agent 实现模块，`main.py` 是交互入口。

```text
请输入任务描述（或输入 'exit' 退出）：查看工作区有哪些文件
```

## 实现要点

1. `agent.py` 读取 `.env`，把 `DEEPSEEK_API_KEY` 映射为子进程的 `ANTHROPIC_AUTH_TOKEN`。
2. `ANTHROPIC_BASE_URL` 指向 `https://api.deepseek.com/anthropic`，模型使用 `deepseek-flash`。
3. `tools=["Read", "Glob", "Grep"]` 只开放只读内置工具；`allowed_tools` 让这些工具无需人工确认。`allowed_tools` 只是免确认列表，不能限制工具，限制工具要用 `tools`。
4. `run_turn()` 每轮创建一个 `ClaudeSDKClient`：第一轮返回 `session_id`，之后用 `resume=session_id` 恢复同一个会话。
5. `CLAUDE_CONFIG_DIR` 指向工作区内的 `.claude-local`。原因是当前运行环境禁止写用户目录，Claude Code 默认创建 `C:\Users\gouliyang\.claude` 时会得到 `EPERM`，随后继续运行但不保存 transcript，导致 `resume` 报 `No conversation found with session ID`。
6. 会话记录保存在 `.claude-local\projects\<编码后的工作目录>\<session-id>.jsonl`。该目录已加入 `.gitignore`，其中可能包含完整对话和工具读取到的内容，不要提交到版本库。

已实际验证：设置 `CLAUDE_CONFIG_DIR` 后，内置 CLI 的 `--resume <session_id>` 能正确读到上一轮的回答。

运行成功时 stderr 可能出现 `[claude-code:unrecognized_model] {"model":"deepseek-flash",...}`。这是 Claude Code 对第三方模型 ID 的诊断提示，不影响请求和结果，可以忽略。

## 扩展

- 需要写文件、运行命令：把 `Edit`、`Write`、`Bash` 等加入 `tools` 和 `allowed_tools`，但自动批准 `Bash` 风险较高，建议只给必要的工具。
- 当前 `main.py` 在一次运行内会保存 `session_id` 并传给下一轮的 `resume`，所以同一次运行内可以多轮对话。
- 目前 `session_id` 只存在内存变量里，退出 `main.py` 后不会自动恢复；跨进程恢复时需要在收到 `ResultMessage` 时把 `session_id` 保存到文件/数据库，下次启动读取后再 `resume=session_id`。
- 自定义工具：用 `@tool` + `create_sdk_mcp_server()` 定义进程内工具，并在 `allowed_tools` 中加入 `mcp__<服务器名>__<工具名>`。
