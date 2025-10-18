"""
脚本说明：
    本文件用于快速生成脚本开发模板，并提供参考脚本内容，方便后续复制与调整。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


REFERENCE_SCRIPT = """#!/usr/bin/env python3
# -*- coding: utf-8 -*-
\"\"\"示例脚本：展示如何访问数据库并打印结果\"\"\"

import sqlite3
from pathlib import Path
from typing import Any


def run_sample_query(db_path: Path) -> list[tuple[Any, ...]]:
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        return cursor.fetchall()
    finally:
        conn.close()


def main() -> None:
    data_directory = Path(__file__).resolve().parents[1] / "data.db"
    result = run_sample_query(data_directory)
    print("当前数据库中的表：", result)


if __name__ == "__main__":
    main()
"""
"""
以上参考脚本展示了如何连接到 SQLite 数据库并输出所有数据表名称。
"""


@dataclass
class ScriptTemplate:
    """存放参考脚本信息的简单数据结构。"""

    name: str
    description: str
    content: str

    def save(self, target_path: Path, overwrite: bool = False) -> Path:
        """将参考脚本内容写入目标路径。"""
        if target_path.exists() and not overwrite:
            raise FileExistsError(f"目标文件已存在：{target_path}")
        target_path.write_text(self.content, encoding="utf-8")
        return target_path


def load_reference_template() -> ScriptTemplate:
    """创建包含参考脚本的模板实例。"""
    return ScriptTemplate(
        name="示例数据库查询脚本",
        description="演示如何读取 SQLite 数据库表名",
        content=REFERENCE_SCRIPT,
    )


def export_reference_script(
    destination: Optional[Path] = None,
    overwrite: bool = False,
) -> Path:
    """导出参考脚本到指定目录，默认存放在当前目录。"""
    template = load_reference_template()
    if destination is None:
        destination = Path.cwd() / "reference_example.py"
    target_path = destination if destination.suffix else destination.with_suffix(".py")
    saved_path = template.save(target_path, overwrite=overwrite)
    return saved_path


def preview_reference_script() -> str:
    """返回参考脚本内容，便于在终端中直接查看。"""
    return REFERENCE_SCRIPT


def main() -> None:
    """默认行为：在终端输出参考脚本内容。"""
    print("===== 参考脚本开始 =====")
    print(preview_reference_script())
    print("===== 参考脚本结束 =====")


if __name__ == "__main__":
    main()
