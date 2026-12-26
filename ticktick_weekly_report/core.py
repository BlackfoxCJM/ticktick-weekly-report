"""Core parsing and report rendering.

TickTick backup CSV layout (observed from real exports):
- The first rows are metadata (export date, version, status legend).
- Then a header row containing "List Name" and "Title".
- Status: 0 = pending, 1 = completed, 2 = completed/archived, -1 = deleted.
- Priority: 0 = none, 1 = low, 3 = medium, 5 = high.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

PRIORITY_LABELS = {5: "高", 3: "中", 1: "低", 0: ""}
COMPLETED_STATUSES = {"1", "2"}


@dataclass
class Task:
    list_name: str
    title: str
    priority: int = 0
    status: str = "0"
    completed_at: datetime | None = None
    due_at: datetime | None = None
    tags: list[str] = field(default_factory=list)
    parent_id: str = ""
    task_id: str = ""

    @property
    def is_completed(self) -> bool:
        return self.status in COMPLETED_STATUSES


def _parse_datetime(value: str) -> datetime | None:
    value = (value or "").strip()
    if not value:
        return None
    # TickTick writes e.g. 2026-12-25T10:30:00+0800 or with a colon offset.
    for fmt in (
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S.%f%z",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
    ):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def parse_backup(text: str) -> list[Task]:
    """Parse the text of a TickTick backup CSV into tasks."""
    text = text.lstrip("\ufeff")
    lines = text.splitlines()
    header_index = None
    for i, line in enumerate(lines):
        if "List Name" in line and "Title" in line:
            header_index = i
            break
    if header_index is None:
        raise ValueError(
            "找不到表头行（需要包含 List Name 和 Title），"
            "请确认这是滴答清单/TickTick 导出的备份 CSV。"
        )

    reader = csv.DictReader(io.StringIO("\n".join(lines[header_index:])))
    tasks: list[Task] = []
    for row in reader:
        title = (row.get("Title") or "").strip()
        if not title:
            continue
        try:
            priority = int(float(row.get("Priority") or 0))
        except ValueError:
            priority = 0
        tags = [t.strip() for t in (row.get("Tags") or "").split(",") if t.strip()]
        tasks.append(
            Task(
                list_name=(row.get("List Name") or "未分类").strip() or "未分类",
                title=title,
                priority=priority,
                status=(row.get("Status") or "0").strip(),
                completed_at=_parse_datetime(row.get("Completed Time") or ""),
                due_at=_parse_datetime(row.get("Due Date") or ""),
                tags=tags,
                parent_id=(row.get("parentId") or "").strip(),
                task_id=(row.get("taskId") or "").strip(),
            )
        )
    return tasks


def load_backup(path: str | Path) -> list[Task]:
    return parse_backup(Path(path).read_text(encoding="utf-8-sig"))


def week_range(anchor: date) -> tuple[date, date]:
    """Monday..Sunday range containing ``anchor``."""
    monday = anchor - timedelta(days=anchor.weekday())
    return monday, monday + timedelta(days=6)


def _in_range(moment: datetime | None, start: date, end: date) -> bool:
    return moment is not None and start <= moment.date() <= end


def _tags_suffix(task: Task) -> str:
    return "".join(f" #{tag}" for tag in task.tags)


def _nested(tasks: list[Task]) -> list[tuple[Task, int]]:
    """Return (task, depth) with subtasks indented under their parent.

    A subtask whose parent is not in ``tasks`` (e.g. parent completed in an
    earlier week) is shown at top level so nothing is silently dropped.
    """
    ids = {t.task_id for t in tasks if t.task_id}
    children: dict[str, list[Task]] = {}
    roots: list[Task] = []
    for task in tasks:
        if task.parent_id and task.parent_id in ids and task.parent_id != task.task_id:
            children.setdefault(task.parent_id, []).append(task)
        else:
            roots.append(task)
    ordered: list[tuple[Task, int]] = []
    seen: set[int] = set()

    def visit(task: Task, depth: int) -> None:
        if id(task) in seen:  # guard against parent cycles in odd exports
            return
        seen.add(id(task))
        ordered.append((task, depth))
        for child in children.get(task.task_id, []):
            visit(child, depth + 1)

    for root in roots:
        visit(root, 0)
    for task in tasks:  # anything unreachable through a cycle still shows
        visit(task, 0)
    return ordered


def render_report(
    tasks: list[Task],
    start: date,
    end: date,
    *,
    include_pending: bool = True,
) -> str:
    """Render a Markdown weekly report for ``start``..``end`` (inclusive)."""
    completed = [
        t for t in tasks if t.is_completed and _in_range(t.completed_at, start, end)
    ]
    # High priority first, then chronological.
    completed.sort(key=lambda t: (-t.priority, t.completed_at or datetime.min))

    lines: list[str] = []
    lines.append(f"# 周报（{start.isoformat()} ~ {end.isoformat()}）")
    lines.append("")
    lines.append(f"本周完成 **{len(completed)}** 项。")
    lines.append("")

    if completed:
        lines.append("## 本周完成")
        lines.append("")
        by_list: dict[str, list[Task]] = {}
        for task in completed:
            by_list.setdefault(task.list_name, []).append(task)
        for list_name in sorted(by_list):
            lines.append(f"### {list_name}")
            lines.append("")
            for task, depth in _nested(by_list[list_name]):
                label = PRIORITY_LABELS.get(task.priority, "")
                prefix = f"[{label}] " if label else ""
                when = task.completed_at.strftime("%m-%d") if task.completed_at else ""
                suffix = f"（{when}）" if when else ""
                indent = "  " * depth
                lines.append(f"{indent}- {prefix}{task.title}{suffix}{_tags_suffix(task)}")
            lines.append("")
    else:
        lines.append("## 本周完成")
        lines.append("")
        lines.append("（本时间段内没有已完成任务）")
        lines.append("")

    if include_pending:
        pending = [
            t
            for t in tasks
            if not t.is_completed
            and t.status != "-1"
            and (
                (t.due_at is not None and t.due_at.date() <= end + timedelta(days=7))
                # Undated medium/high-priority work is easy to forget in a
                # weekly report, so surface it instead of dropping it.
                or (t.due_at is None and t.priority >= 3)
            )
        ]
        pending.sort(key=lambda t: (-t.priority, t.due_at.date() if t.due_at else date.max))
        lines.append("## 下周计划 / 待跟进")
        lines.append("")
        if pending:
            for task, depth in _nested(pending):
                label = PRIORITY_LABELS.get(task.priority, "")
                prefix = f"[{label}] " if label else ""
                if task.due_at:
                    due_text = f"（截止 {task.due_at.strftime('%m-%d')}）"
                    overdue = " ⚠️已逾期" if task.due_at.date() <= end else ""
                else:
                    due_text, overdue = "（无截止日期）", ""
                indent = "  " * depth
                lines.append(
                    f"{indent}- {prefix}[{task.list_name}] {task.title}"
                    f"{due_text}{overdue}{_tags_suffix(task)}"
                )
        else:
            lines.append("（暂无临近截止的待办）")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"
