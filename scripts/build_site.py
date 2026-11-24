#!/usr/bin/env python3
"""Validate paper notes and build the dependency-free static site."""

from __future__ import annotations

import argparse
import ast
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
CONTENT_DIR = ROOT / "content" / "papers"
MEDIA_DIR = ROOT / "content" / "media"
TAG_TAXONOMY = ROOT / "content" / "tag-taxonomy.json"
SITE_CONFIG = ROOT / "site.config.json"
DIST_DIR = ROOT / "dist"
LOCAL_ASSETS = ("styles.css", "papers.js", "markdown.js", "diagrams.js", "app.js")
MAX_MEDIA_BYTES = 3 * 1024 * 1024
IMAGE_PATTERN = re.compile(
    r'^!\[([^\]\n]+)\]\((\.\./media/[a-z0-9-]+/[a-z0-9][a-z0-9._-]*\.(?:png|jpe?g|webp|gif))\s+"([^"\n]+)"\)\s*$',
    re.IGNORECASE | re.MULTILINE,
)
REQUIRED_FIELDS = {
    "title", "paper_url", "authors", "venue", "published", "read_date",
    "status", "tags", "one_liner",
}
REQUIRED_SECTIONS = (
    "研究问题", "核心方法", "关键发现", "我的提问",
    "局限与疑问", "我的判断", "下次只看这些",
)


class ContentError(ValueError):
    pass


class PluginError(RuntimeError):
    pass


def render_site_index(current_year: int) -> str:
    try:
        config = json.loads(SITE_CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ContentError("无法读取有效的 site.config.json") from exc
    if not isinstance(config, dict) or set(config) != {"author", "copyright_start_year"}:
        raise ContentError("site.config.json 必须只包含 author 和 copyright_start_year")

    author = config["author"]
    start_year = config["copyright_start_year"]
    if not isinstance(author, str) or not 1 <= len(author.strip()) <= 100 or any(
        unicodedata.category(char).startswith("C") for char in author
    ):
        raise ContentError("site.config.json 的 author 必须是 1–100 字符的有效文本")
    if type(start_year) is not int or not 1900 <= start_year <= current_year:
        raise ContentError("site.config.json 的 copyright_start_year 必须是有效的起始年份")

    try:
        template = (ROOT / "index.html").read_text(encoding="utf-8")
    except OSError as exc:
        raise ContentError("无法读取 index.html 模板") from exc
    if template.count("{{SITE_AUTHOR}}") != 2 or template.count("{{COPYRIGHT_YEARS}}") != 1:
        raise ContentError("index.html 缺少预期的站点作者或版权年份占位符")
    years = str(start_year) if start_year == current_year else f"{start_year}–{current_year}"
    return (template.replace("{{SITE_AUTHOR}}", html.escape(author.strip(), quote=True))
            .replace("{{COPYRIGHT_YEARS}}", years))


def load_tag_groups() -> list[dict]:
    try:
        groups = json.loads(TAG_TAXONOMY.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ContentError(f"无法读取标签分类：{exc}") from exc
    if not isinstance(groups, list) or not groups:
        raise ContentError("标签分类必须是非空分组列表")
    seen = set()
    for group in groups:
        if not isinstance(group, dict) or not isinstance(group.get("label"), str) or not group["label"].strip():
            raise ContentError("标签分组必须包含名称")
        if not isinstance(group.get("tags"), list) or not group["tags"]:
            raise ContentError("标签分组必须包含 tags 列表")
        for tag in group["tags"]:
            if not isinstance(tag, dict) or any(
                not isinstance(tag.get(field), str) or not tag[field].strip()
                for field in ("key", "label", "description")
            ):
                raise ContentError("分类标签必须包含 key、label 与 description")
            if tag["key"] in seen:
                raise ContentError(f"分类标签重复：{tag['key']}")
            seen.add(tag["key"])
            aliases = tag.get("aliases", [])
            if not isinstance(aliases, list) or not all(isinstance(alias, str) and alias.strip() for alias in aliases):
                raise ContentError(f"分类标签 {tag['key']} 的 aliases 必须是文本列表")
    return groups


def validate_images(body: str, slug: str, note_path: Path) -> str:
    # Fenced examples are displayed as code, so their image paths are literal.
    result, prose = [], []
    fence = None
    for line in body.splitlines(keepends=True):
        trimmed = line.strip()
        if fence is not None:
            result.append(line)
            if re.fullmatch(re.escape(fence[0]) + "{" + str(len(fence)) + r",}\s*", trimmed):
                fence = None
        else:
            opening = re.fullmatch(r"(`{3,}|~{3,})[^`~]*", trimmed)
            if opening:
                result.append(validate_image_prose("".join(prose), slug, note_path))
                prose.clear()
                fence = opening.group(1)
                result.append(line)
            else:
                prose.append(line)
    result.append(validate_image_prose("".join(prose), slug, note_path))
    return "".join(result)


def validate_image_prose(body: str, slug: str, note_path: Path) -> str:
    matches = list(IMAGE_PATTERN.finditer(body))
    if body.count("![") != len(matches):
        raise ContentError(
            "图片语法无效；请使用 ![替代文本](../media/<slug>/image.webp \"图号、来源与许可\")"
        )

    media_root = MEDIA_DIR.resolve()
    expected_dir = MEDIA_DIR / slug
    expected_prefix = f"../media/{slug}/"
    for match in matches:
        alt_text, relative_path, caption = match.groups()
        if not alt_text.strip():
            raise ContentError("图片必须包含非空替代文本")
        if not caption or not caption.strip():
            raise ContentError(f"图片 {relative_path} 必须包含图注与来源")
        if not relative_path.startswith(expected_prefix):
            raise ContentError(
                f"图片 {relative_path} 必须放在 content/media/{slug}/ 并使用 ../media/{slug}/... 引用"
            )

        candidate = note_path.parent / relative_path
        if expected_dir.is_symlink() or candidate.is_symlink():
            raise ContentError(f"图片不能使用符号链接：{relative_path}")
        media_path = candidate.resolve()
        try:
            media_path.relative_to(media_root)
            media_path.relative_to(expected_dir.resolve())
        except ValueError as exc:
            raise ContentError(f"图片路径越界：{relative_path}") from exc
        if not media_path.is_file():
            raise ContentError(f"图片不存在：{relative_path}")
        if media_path.stat().st_size > MAX_MEDIA_BYTES:
            size_mb = media_path.stat().st_size / (1024 * 1024)
            raise ContentError(f"图片超过 3 MiB：{relative_path} ({size_mb:.2f} MiB)")
        with media_path.open("rb") as media_file:
            header = media_file.read(12)
        suffix = media_path.suffix.lower()
        valid_header = {
            ".png": header.startswith(b"\x89PNG\r\n\x1a\n"),
            ".jpg": header.startswith(b"\xff\xd8\xff"),
            ".jpeg": header.startswith(b"\xff\xd8\xff"),
            ".webp": header.startswith(b"RIFF") and header[8:12] == b"WEBP",
            ".gif": header.startswith((b"GIF87a", b"GIF89a")),
        }
        if not valid_header.get(suffix, False):
            raise ContentError(f"图片格式与扩展名不符：{relative_path}")

    return IMAGE_PATTERN.sub(
        lambda match: f'![{match.group(1)}]({match.group(2)[3:]} "{match.group(3)}")',
        body,
    )


def parse_scalar(raw: str):
    raw = raw.strip()
    if not raw:
        return ""
    if raw.startswith("[") and raw.endswith("]"):
        try:
            return ast.literal_eval(raw)
        except (SyntaxError, ValueError) as exc:
            raise ContentError(f"无法解析列表 {raw!r}") from exc
    if (raw.startswith('"') and raw.endswith('"')) or (raw.startswith("'") and raw.endswith("'")):
        return raw[1:-1]
    if re.fullmatch(r"-?\d+", raw):
        return int(raw)
    return raw


def parse_note(path: Path) -> dict:
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.DOTALL)
    if not match:
        raise ContentError("必须以 --- 包围的元数据开头")

    metadata = {}
    for line_number, line in enumerate(match.group(1).splitlines(), start=2):
        if not line.strip():
            continue
        if ":" not in line:
            raise ContentError(f"第 {line_number} 行不是 key: value 格式")
        key, raw_value = line.split(":", 1)
        metadata[key.strip()] = parse_scalar(raw_value)

    missing = sorted(REQUIRED_FIELDS - metadata.keys())
    if missing:
        raise ContentError(f"缺少字段：{', '.join(missing)}")
    if not isinstance(metadata["one_liner"], str):
        raise ContentError("one_liner 必须是文本，可留空")
    paper_url = metadata["paper_url"]
    if not isinstance(paper_url, str) or (paper_url and (
        urlparse(paper_url).scheme != "https" or not urlparse(paper_url).netloc
    )):
        raise ContentError("paper_url 必须是 HTTPS 链接或空字符串")
    if not isinstance(metadata["tags"], list) or not metadata["tags"]:
        raise ContentError("tags 必须是至少含一个主题的列表")
    if not all(isinstance(tag, str) and tag.strip() for tag in metadata["tags"]):
        raise ContentError("tags 中的每一项都必须是非空文本")
    if "search_terms" in metadata and (
        not isinstance(metadata["search_terms"], list)
        or not all(isinstance(term, str) and term.strip() for term in metadata["search_terms"])
    ):
        raise ContentError("search_terms 必须是非空文本组成的列表")
    if "display_title" in metadata and (
        not isinstance(metadata["display_title"], str)
        or not metadata["display_title"].strip()
        or len(metadata["display_title"]) > 120
    ):
        raise ContentError("display_title 必须是 1–120 字符的非空文本")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(metadata["read_date"])):
        raise ContentError("read_date 必须使用 YYYY-MM-DD")
    try:
        datetime.strptime(str(metadata["read_date"]), "%Y-%m-%d")
    except ValueError as exc:
        raise ContentError("read_date 必须使用 YYYY-MM-DD") from exc
    if metadata.get("read_at"):
        try:
            read_at = datetime.fromisoformat(str(metadata["read_at"]).replace("Z", "+00:00"))
        except ValueError as exc:
            raise ContentError("read_at 必须使用带时区的 ISO 8601 时间") from exc
        if read_at.tzinfo is None:
            raise ContentError("read_at 必须包含时区，例如 +08:00")
        if read_at.date().isoformat() != str(metadata["read_date"]):
            raise ContentError("read_at 的本地日期必须与 read_date 一致")
    if not str(metadata["title"]).strip():
        raise ContentError("title 不能为空")

    slug = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", path.stem)
    body = match.group(2).strip()
    if body.count("$$") % 2:
        raise ContentError("独立公式的 $$ 分隔符没有成对闭合")
    if body.count("\\[") != body.count("\\]"):
        raise ContentError("独立公式的 \\[ 与 \\] 分隔符没有成对闭合")
    headings = set(re.findall(r"^##\s+(.+?)\s*$", body, re.MULTILINE))
    missing_sections = [section for section in REQUIRED_SECTIONS if section not in headings]
    if missing_sections:
        raise ContentError(f"缺少章节：{', '.join(missing_sections)}")
    body = validate_images(body, slug, path)

    metadata["slug"] = slug
    metadata["body"] = body
    metadata["source_file"] = path.name
    return metadata


def load_papers() -> list[dict]:
    known_tags = {tag["key"] for group in load_tag_groups() for tag in group["tags"]}
    papers, errors, seen_slugs = [], [], set()
    for path in sorted(CONTENT_DIR.glob("*.md")):
        try:
            paper = parse_note(path)
            if not 1 <= len(paper["tags"]) <= 5 or len(set(paper["tags"])) != len(paper["tags"]):
                raise ContentError("每篇记录需 1–5 个不重复的分类标签")
            unknown = set(paper["tags"]) - known_tags
            if unknown:
                raise ContentError(f"未定义的分类标签：{', '.join(sorted(unknown))}；请使用 content/tag-taxonomy.json 中的 key")
            if paper["slug"] in seen_slugs:
                raise ContentError(f"slug 重复：{paper['slug']}")
            seen_slugs.add(paper["slug"])
            papers.append(paper)
        except ContentError as exc:
            errors.append(f"{path.relative_to(ROOT)}: {exc}")
    if errors:
        raise ContentError("\n".join(errors))
    if not papers:
        raise ContentError("content/papers 中没有阅读记录")
    return sorted(
        papers,
        key=lambda item: (item["read_date"], item.get("read_at", ""), item["title"]),
        reverse=True,
    )


def write_data(path: Path, papers: list[dict]) -> None:
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tag_groups": load_tag_groups(),
        "papers": papers,
    }
    json_text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    path.write_text(f"window.PAPER_RECAP_DATA = {json_text};\n", encoding="utf-8")


def version_asset_urls(site_index: str, asset_dir: Path) -> str:
    for filename in LOCAL_ASSETS:
        reference = f'assets/{filename}"'
        if site_index.count(reference) != 1:
            raise ContentError(f"index.html 必须包含一个 {reference[:-1]} 引用")
        try:
            version = hashlib.sha256((asset_dir / filename).read_bytes()).hexdigest()[:16]
        except OSError as exc:
            raise ContentError(f"无法读取构建资源：{filename}") from exc
        site_index = site_index.replace(reference, f'assets/{filename}?v={version}"')
    return site_index


def build(papers: list[dict]) -> None:
    site_index = render_site_index(datetime.now(timezone(timedelta(hours=8))).year)
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    (DIST_DIR / "assets").mkdir(parents=True)
    for filename in ("404.html", ".nojekyll"):
        shutil.copy2(ROOT / filename, DIST_DIR / filename)
    for filename in ("styles.css", "markdown.js", "diagrams.js", "app.js"):
        shutil.copy2(ROOT / "assets" / filename, DIST_DIR / "assets" / filename)
    if MEDIA_DIR.exists():
        shutil.copytree(MEDIA_DIR, DIST_DIR / "media")
    write_data(DIST_DIR / "assets" / "papers.js", papers)
    site_index = version_asset_urls(site_index, DIST_DIR / "assets")
    (DIST_DIR / "index.html").write_text(site_index, encoding="utf-8")


def run_pdf_export_plugin() -> None:
    enabled = os.environ.get("ENABLE_PDF_EXPORT", "true").strip().lower()
    if enabled not in {"", "true", "false"}:
        raise PluginError("ENABLE_PDF_EXPORT 必须为 true 或 false")
    if enabled == "false":
        return
    entry = ROOT / "plugins" / "pdf-export" / "build.py"
    try:
        for candidate in (ROOT / "plugins", entry.parent, entry):
            if candidate.is_symlink():
                raise PluginError("PDF 插件路径不允许符号链接")
        if not entry.exists():
            return
        if not entry.is_file() or not entry.resolve().is_relative_to(ROOT.resolve()):
            raise PluginError("PDF 插件入口无效")
        subprocess.run([sys.executable, str(entry)], cwd=ROOT, check=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        raise PluginError("无法接入 PDF 插件；请检查上方错误，或使用 --skip-plugins 构建基础网站") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="仅校验内容，不创建 dist")
    parser.add_argument("--skip-plugins", action="store_true", help="仅构建基础网站，跳过可选插件")
    args = parser.parse_args()
    try:
        papers = load_papers()
        if not args.check:
            build(papers)
            if not args.skip_plugins:
                run_pdf_export_plugin()
    except ContentError as exc:
        print(f"内容校验失败：\n{exc}", file=sys.stderr)
        return 1
    except PluginError as exc:
        print(f"插件接入失败：{exc}", file=sys.stderr)
        return 1
    action = "校验通过" if args.check else "构建完成"
    print(f"{action}：{len(papers)} 篇阅读记录")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
