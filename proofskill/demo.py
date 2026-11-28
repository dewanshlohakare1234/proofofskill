DEMO_FILES = [
    {
        "repo": "demo/taskflow",
        "path": "async_queue.py",
        "language": "python",
        "content": (
            "import asyncio\n"
            "import time\n"
            "from dataclasses import dataclass\n"
            "\n"
            "\n"
            "@dataclass\n"
            "class Task:\n"
            "    id: str\n"
            "    payload: dict\n"
            "    created_at: float\n"
            "\n"
            "\n"
            "class TaskQueue:\n"
            "    def __init__(self, concurrency: int = 4):\n"
            "        self.concurrency = concurrency\n"
            "        self.pending = {}\n"
            "        self.running = []\n"
            "\n"
            "    async def submit(self, task_id: str, payload: dict) -> str:\n"
            "        \"\"\"Queue a task for background execution.\"\"\"\n"
            "        self.pending[task_id] = Task(task_id, payload, time.monotonic())\n"
            "        return task_id\n"
            "\n"
            "    async def _worker(self, queue_name: str, n: int):\n"
            "        while True:\n"
            "            task = self.pending.pop(queue_name, None)\n"
            "            if task is None:\n"
            "                await asyncio.sleep(0.05)\n"
            "                continue\n"
            "            result = await self._process(task)\n"
            "            self.running.append(result)\n"
            "\n"
            "    async def _process(self, task):\n"
            "        await asyncio.sleep(0.01)\n"
            "        return task.payload\n"
        ),
    },
    {
        "repo": "demo/api-core",
        "path": "server.py",
        "language": "python",
        "content": (
            "from fastapi import FastAPI\n"
            "from pydantic import BaseModel\n"
            "\n"
            "app = FastAPI()\n"
            "\n"
            "\n"
            "class JobIn(BaseModel):\n"
            "    queue: str\n"
            "    payload: dict\n"
            "\n"
            "\n"
            "@app.post(\"/jobs\")\n"
            "def create_job(job: JobIn):\n"
            "    job_id = job.queue + \"-\" + str(abs(hash(job.payload)) % 10000)\n"
            "    return {\"id\": job_id, \"status\": \"queued\"}\n"
        ),
    },
    {
        "repo": "demo/taskflow",
        "path": "queue_store.ts",
        "language": "typescript",
        "content": (
            "export class QueueStore {\n"
            "  private map = new Map<string, { payload: unknown; enqueuedAt: number }>();\n"
            "\n"
            "  async enqueue(id: string, payload: unknown): Promise<void> {\n"
            "    this.map.set(id, { payload, enqueuedAt: Date.now() });\n"
            "  }\n"
            "\n"
            "  async dequeue(name: string): Promise<unknown | undefined> {\n"
            "    for (const [key, value] of this.map) {\n"
            "      if (value.payload && (value.payload as any).queue === name) {\n"
            "        this.map.delete(key);\n"
            "        return value.payload;\n"
            "      }\n"
            "    }\n"
            "    return undefined;\n"
            "  }\n"
            "}\n"
        ),
    },
]

DEMO_COMMITS = {
    "demo/taskflow": [
        {"sha": "a1", "date": "2026-11-18T09:12:00Z", "message": "feat: add task queue with workers", "author_name": "Demo Dev"},
        {"sha": "a2", "date": "2026-11-17T14:03:00Z", "message": "fix: handle empty queue pop", "author_name": "Demo Dev"},
        {"sha": "a3", "date": "2026-11-16T11:45:00Z", "message": "chore: bump deps", "author_name": "Demo Dev"},
        {"sha": "a4", "date": "2026-11-15T16:20:00Z", "message": "docs: update queue usage", "author_name": "Demo Dev"},
        {"sha": "a5", "date": "2026-11-14T08:30:00Z", "message": "refactor: extract worker loop", "author_name": "Demo Dev"},
        {"sha": "a6", "date": "2026-11-13T13:55:00Z", "message": "test: add worker concurrency tests", "author_name": "Demo Dev"},
        {"sha": "a7", "date": "2026-11-12T10:00:00Z", "message": "perf: reuse task objects", "author_name": "Demo Dev"},
        {"sha": "a8", "date": "2026-11-11T09:40:00Z", "message": "feat: task retries with backoff", "author_name": "Demo Dev"},
        {"sha": "a9", "date": "2026-11-10T15:25:00Z", "message": "fix: race on pending map", "author_name": "Demo Dev"},
        {"sha": "b1", "date": "2026-11-09T12:10:00Z", "message": "chore: setup repo", "author_name": "Demo Dev"},
        {"sha": "b2", "date": "2026-11-08T17:35:00Z", "message": "feat: initial queue implementation", "author_name": "Demo Dev"},
        {"sha": "b3", "date": "2026-11-07T21:05:00Z", "message": "feat: add type hints across queue module\n\nCo-authored-by: GitHub Copilot <copilot@github.com>", "author_name": "Demo Dev"},
        {"sha": "b4", "date": "2026-11-06T22:40:00Z", "message": "refactor: rework worker loop\n\nCo-authored-by: Claude <noreply@anthropic.com>", "author_name": "Demo Dev"},
    ],
    "demo/api-core": [
        {"sha": "c1", "date": "2026-11-19T08:00:00Z", "message": "feat: add job endpoint", "author_name": "Demo Dev"},
        {"sha": "c2", "date": "2026-11-19T07:45:00Z", "message": "fix: hash collision in job ids", "author_name": "Demo Dev"},
        {"sha": "c3", "date": "2026-11-18T18:30:00Z", "message": "chore: add fastapi deps", "author_name": "Demo Dev"},
        {"sha": "c4", "date": "2026-11-17T09:15:00Z", "message": "docs: api readme", "author_name": "Demo Dev"},
        {"sha": "c5", "date": "2026-11-16T14:40:00Z", "message": "refactor: split models", "author_name": "Demo Dev"},
        {"sha": "c6", "date": "2026-11-15T11:20:00Z", "message": "feat: status endpoint", "author_name": "Demo Dev"},
    ],
}


def build_signals():
    commits = [c for lst in DEMO_COMMITS.values() for c in lst]
    commits.sort(key=lambda c: c.get("date") or "")
    return {
        "profile": {
            "login": "demo",
            "name": "Demo Dev",
            "avatar_url": "https://github.com/demo.png",
            "bio": "Full-stack developer building async tooling and APIs.",
            "public_repos": 12,
            "followers": 128,
            "created_at": "2021-03-14T00:00:00Z",
        },
        "warnings": [],
        "languages": {"Python": 48.0, "TypeScript": 32.0, "Go": 20.0},
        "commits": commits,
        "commits_by_repo": DEMO_COMMITS,
        "prs": 7,
        "files": list(DEMO_FILES),
        "repo_names": ["demo/taskflow", "demo/api-core"],
        "readme": "# TaskFlow\n\nAsync task queue library with workers, retries and backoff.\n\n## Run\n\n```bash\npip install taskflow\n```\n",
        "tree_paths": [
            "README.md",
            "async_queue.py",
            "server.py",
            ".cursorrules",
            "CLAUDE.md",
            "tests/test_queue.py",
            "requirements.txt",
        ],
    }
