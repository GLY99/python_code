import asyncio
from agent import run_turn


async def main():
    session_id = None  # 如果跨进程使用，启动时从文件/数据库读取

    while True:
        prompt = input("请输入任务描述（或输入 'exit' 退出）：").strip()

        if prompt.lower() == "exit":
            return 0
        if not prompt:
            continue

        session_id = await run_turn(prompt, session_id)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
