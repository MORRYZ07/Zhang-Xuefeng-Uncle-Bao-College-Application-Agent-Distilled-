#!/usr/bin/env python3
"""
雪峰&暴叔AGENT — GitHub Release 打包脚本

生成干净的发布 ZIP 包，排除开发文件，只保留用户需要的文件。

用法:
    python build_release.py            # 打包当前版本
    python build_release.py --version v3.1  # 指定版本号
    python build_release.py --dry-run  # 预览会打包哪些文件（不实际打包）
"""

import os
import sys
import zipfile
import argparse
from pathlib import Path

# 修复 Windows Git Bash 的 GBK 编码问题
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ── 项目根目录（脚本所在目录）──
ROOT = Path(__file__).resolve().parent

# ── 发布文件清单 ──
# 这些文件/目录会被打包进发布 ZIP

INCLUDE = [
    # === 核心程序 ===
    "server.py",                # Web 服务器 + 前端 SPA（主程序）
    "agent.py",                 # CLI 对话版本
    "clean_data.py",            # 数据库清洗工具
    "gaokao_data.py",           # 实时搜索模块
    "rebuild_db.py",            # 数据库重建脚本

    # === 数据 ===
    "admission_clean.db.gz",    # 24省42万条录取数据（首次运行自动解压）

    # === 知识库 ===
    "knowledge_base.md",        # 志愿填报知识库（17个模块）
    "system_prompt.md",         # 系统提示词设计文档
    "prompt_fun.md",            # 娱乐模式提示词

    # === 文档 ===
    "README.md",                # 项目说明
    "LICENSE",                  # MIT 开源协议
    "TUTORIAL.md",              # 使用教程
    ".env.example",             # 配置文件模板

    # === 中文教程 ===
    "小白教程-零基础也能用.md",
    "提问模板-这样问最准.md",
    "更新说明.md",

    # === Windows 快捷启动 ===
    "启动.bat",
    "打开我.html",

    # === 宣传素材 ===
    "宣传视频稿.md",
    "志愿先驱-宣传视频稿.md",

    # === 图片资源 ===
    "img_baoshu.jpg",           # 暴叔头像
    "img_scifi.png",            # 科幻风背景
    "img_suit.png",             # 张雪峰头像
    "demo-preview.gif",         # 功能演示 GIF

    # === 示例 ===
    "examples/demo_conversation.md",

    # === 宣传视频制作工具 ===
    "zhiyuan-video/build_video.py",
    "zhiyuan-video/index.html",
]

# ── 明确排除（以防万一出现在 INCLUDE 对应的目录里）──
EXCLUDE_PATTERNS = [
    "__pycache__",
    "*.pyc",
    "*.pyo",
    ".git",
    ".gitignore",
    "CLAUDE.md",
    ".env",
    ".env.local",
    "Thumbs.db",
    ".DS_Store",
    "desktop.ini",
    "*.tmp",
    "admission_clean.db",       # 未压缩版（太大，用户从 .gz 自解压）
]


def get_version() -> str:
    """从 git tag 获取版本号，回退到 'latest'"""
    try:
        import subprocess
        # 先尝试获取带 tag 的描述
        result = subprocess.run(
            ["git", "describe", "--tags", "--abbrev=0"],
            cwd=ROOT, capture_output=True, text=True
        )
        if result.returncode == 0 and result.stdout.strip():
            tag = result.stdout.strip()
            if tag.startswith("v"):
                return tag
            return f"v{tag}"
    except Exception:
        pass

    return "latest"


def should_exclude(rel_path: str) -> bool:
    """检查文件是否应该被排除"""
    from fnmatch import fnmatch

    for pattern in EXCLUDE_PATTERNS:
        if fnmatch(rel_path, pattern):
            return True
        # 也检查每一级路径
        for part in Path(rel_path).parts:
            if fnmatch(part, pattern):
                return True
    return False


def collect_files(dry_run: bool = False) -> list[Path]:
    """收集所有需要打包的文件"""
    files = []
    missing = []

    for item in INCLUDE:
        full_path = ROOT / item
        if full_path.is_file():
            files.append(full_path)
        elif full_path.is_dir():
            # 递归收集目录下所有文件
            for f in full_path.rglob("*"):
                if f.is_file():
                    rel = str(f.relative_to(ROOT))
                    if not should_exclude(rel):
                        files.append(f)
        else:
            missing.append(item)

    if missing:
        print("[WARN] 以下文件不存在，已跳过：")
        for m in missing:
            print(f"    - {m}")
        print()

    return sorted(files, key=lambda p: str(p.relative_to(ROOT)))


def build_zip(version: str, dry_run: bool = False) -> Path | None:
    """构建发布 ZIP 包"""
    release_dir = ROOT / "release"
    release_dir.mkdir(exist_ok=True)

    zip_name = f"xuefeng-agent-{version}.zip"
    zip_path = release_dir / zip_name

    # 收集文件
    files = collect_files(dry_run)
    print(f"[INFO] 共 {len(files)} 个文件待打包\n")

    if dry_run:
        print("--- 文件清单 ---")
        total_size = 0
        for f in files:
            rel = f.relative_to(ROOT)
            size = f.stat().st_size
            total_size += size
            size_str = format_size(size)
            print(f"  {size_str:>8}  {rel}")
        print(f"  {'---':>8}  ----")
        print(f"  {format_size(total_size):>8}  总计")
        print(f"\n[INFO] 输出文件名: {zip_name}")
        return None

    # 压缩
    print(f"[INFO] 正在打包 -> {zip_name} ...")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in files:
            rel = str(f.relative_to(ROOT))
            zf.write(f, rel)

    zip_size = zip_path.stat().st_size
    print(f"[OK] 打包完成!")
    print(f"     文件: {zip_path}")
    print(f"     大小: {format_size(zip_size)}")
    print()

    return zip_path


def format_size(size: int) -> str:
    """格式化文件大小"""
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024:
            return f"{size:.1f} {unit}" if unit != "B" else f"{size} B"
        size /= 1024
    return f"{size:.1f} TB"


def main():
    parser = argparse.ArgumentParser(
        description="雪峰&暴叔AGENT — GitHub Release 打包工具"
    )
    parser.add_argument(
        "--version", "-v",
        default=None,
        help="版本号，如 v3.1（默认自动检测）"
    )
    parser.add_argument(
        "--dry-run", "-n",
        action="store_true",
        help="预览模式，只列文件不实际打包"
    )
    args = parser.parse_args()

    version = args.version or get_version()

    print()
    print("=" * 56)
    print("  雪峰&暴叔AGENT - Release 打包")
    print(f"  版本: {version}")
    print("=" * 56)
    print()

    zip_path = build_zip(version, dry_run=args.dry_run)

    if zip_path:
        print("--- 下一步 ---")
        print(f"  前往 GitHub Releases 上传: {zip_path.name}")
        print()
        print(f"  建议发布标题: 雪峰&暴叔AGENT {version}")
        print(f"  建议发布说明: 可复制 README.md 的内容")


if __name__ == "__main__":
    main()
