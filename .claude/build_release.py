#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
《集体主义（Collectivism）》release 合订稿生成器

把根 README.md 的导读正文（<!-- README-BODY --> 之后）与 chapters/ 下六个分册章节 md
合并为两份全本 md：
  .build/full_pdf.md   -> 供 md2book 生成 PDF（含 YAML frontmatter：封面、版权页、自动目录）
  .build/full_web.md   -> 供 md-to-html 生成网页版（无 frontmatter；标题层级整体下移，顶部 # 为书名）

并做发布级整理：
  - 章节标题编号沿用正文「第 N 章」体系（Ch01–Ch20 已连续编号）；
  - 去掉每章标题下紧跟的分隔线；
  - 去掉 README 导读区开头的“仓库元信息”引用块；
  - 页首插入「版权与授权」节（web 版）。

用法： python3 .claude/build_release.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, ".build")
RELEASE = os.path.join(ROOT, "release")
os.makedirs(OUT, exist_ok=True)
os.makedirs(RELEASE, exist_ok=True)

README = os.path.join(ROOT, "README.md")
README_MARKER = "<!-- README-BODY -->"
GUIDE_HEAD = "## 导读 · 内容简介"

BOOK_TITLE = "Collectivism"            # pdf 封面上 title
BOOK_TITLE_CN = "集体主义 · 跨学科思想史著作（全 6 部分 · 20 章）"
AUTHOR = "WorldHema"
REPO_URL = "https://github.com/worldhema/Collectivism-book"
VERSION = "v1.0"
DATE = "2026-09-08"
DESC = ("集体主义究竟是什么？从狩猎采集者的肉食分享到以色列基布兹的集体生活，"
        "从孔子的「克己复礼」到北欧的普遍主义——本书不做辩护也不做批判，"
        "把「集体主义」这道常常被标签化的光谱从头看一遍。")
COPYRIGHT = ("© 2026 WorldHema · 《集体主义（Collectivism）》。个人可免费使用"
             "（学习、阅读、记笔记与非营利分享）；商用（出版发行、销售、付费课程、"
             "营利性转载与改编等）须经作者书面授权。授权与合作请于 GitHub "
             "Issue / Discussions 联系：" + REPO_URL)

# 部分定义：(目录名, 部分标题)
PARTS = [
    ("chapters/Part1_起源与演化", "第 1 部分 · 起源与演化"),
    ("chapters/Part2_思想谱系", "第 2 部分 · 思想谱系"),
    ("chapters/Part3_制度与表现", "第 3 部分 · 制度与表现"),
    ("chapters/Part4_个体与群体", "第 4 部分 · 个体与群体"),
    ("chapters/Part5_比较案例", "第 5 部分 · 比较案例"),
    ("chapters/Part6_当下与未来", "第 6 部分 · 当下与未来"),
]

# ---------------- 基础工具 ----------------
FENCE_RE = re.compile(r"^\s*(```+|~~~+)\w*\s*$")
HEAD_RE = re.compile(r"^(#{1,6})\s+(.*)$")
THEME_RE = re.compile(r"^\s*(---|\*\*\*)\s*$")          # 分隔线
METAQUOTE_RE = re.compile(r"^\s*>")                      # 引用块（用于丢弃导读元信息）


def is_fence(line):
    return bool(FENCE_RE.match(line))


def shift_headings(lines, delta):
    """整体平移标题层级：delta>0 降低层级（# 变 ###），delta<0 升高层级。"""
    out = []
    for ln in lines:
        m = HEAD_RE.match(ln)
        if m:
            lvl = min(max(len(m.group(1)) + delta, 1), 6)
            out.append("#" * lvl + " " + m.group(2))
        else:
            out.append(ln)
    return out


def clean_chapter(path):
    """读一章：去掉首个标题后紧跟的分隔线（标题本身就是章节分隔）。"""
    lines = open(path, encoding="utf-8").read().split("\n")
    hi = next((i for i, ln in enumerate(lines) if HEAD_RE.match(ln)), -1)
    if hi < 0:
        return lines
    j = hi + 1
    while j < len(lines) and lines[j].strip() == "":
        j += 1
    if j < len(lines) and THEME_RE.match(lines[j]):  # 标题后紧跟分隔线 → 去掉
        j += 1
    return lines[:hi + 1] + [""] + lines[j:]


def collapse_blank(text):
    return re.sub(r"\n{4,}", "\n\n\n", text).strip("\n") + "\n"


def guide_lines():
    """取 README 导读正文（marker 之后），丢弃仓库元信息引用块。"""
    lines = open(README, encoding="utf-8").read().split("\n")
    cut = next((k for k, ln in enumerate(lines) if ln.strip() == README_MARKER), -1)
    if cut < 0:
        raise SystemExit("[error] README.md 中未找到 README_MARKER")
    body = lines[cut + 1:]
    # 去掉 导读 标题、其后首段（元信息引用块）
    out, skipq = [], False
    for ln in body:
        if ln.strip() == GUIDE_HEAD:
            continue
        if skipq:                       # 引用块结束
            if ln.strip() != "":
                skipq = False
            else:
                continue
        if METAQUOTE_RE.match(ln):
            skipq = True
            continue
        if not skipq:
            out.append(ln)
    return out


def compose(mode):
    """mode: pdf | web"""
    out = []
    if mode == "pdf":
        fm = (f"---\n"
              f"title: {BOOK_TITLE}\n"
              f"subtitle: {BOOK_TITLE_CN}\n"
              f"author: {AUTHOR}\n"
              f"date: {DATE}\n"
              f"version: {VERSION}\n"
              f"description: {DESC}\n"
              f"copyright: {COPYRIGHT}\n"
              f"---\n")
        out.append(fm)
        out.append("")
        # 导读标题（pdf 用 # 起新章）
        out.append("# 导读 · 内容简介")
        out.append("")
        for ln in guide_lines():
            m = HEAD_RE.match(ln)
            out.append("## " + m.group(2) if m and m.group(1) == "###" else ln)
        out.append("")
    else:
        out.append("# Collectivism · 集体主义")
        out.append("")
        out.append("## 版权与授权")
        out.append("")
        out.append("> **个人可免费使用 · 商用须另行授权**")
        out.append("")
        out.append(f"本作品为《集体主义（Collectivism）》合订阅读版（6 部分 · 20 章），"
                   f"由 **{AUTHOR}** 独立创作，版权归作者所有。")
        out.append("")
        out.append("- **个人使用**：学习、阅读、记笔记与非营利分享，可免费阅读、复制、打印、保存与传播（须保留署名与本授权声明）。")
        out.append("- **商业使用**：出版发行、销售、付费课程、营利性转载/改编等，须事先取得作者书面授权，完整条款见仓库 LICENSE.md。")
        out.append(f"- **取得授权**：请通过本作品 GitHub 仓库发起 Issue 或于 Discussions 留言联系：{REPO_URL}")
        out.append("")
        out.append("## 导读 · 内容简介")
        out.append("")
        out.extend(guide_lines())
        out.append("")

    for d, part_title in PARTS:
        marker = "# " + part_title if mode == "pdf" else "## " + part_title
        out.append(marker)
        out.append("")
        pdir = os.path.join(ROOT, d)
        for fn in sorted(os.listdir(pdir)):
            if not fn.endswith(".md"):
                continue
            lines = clean_chapter(os.path.join(pdir, fn))
            if mode == "web":
                lines = shift_headings(lines, +2)
            out.append("\n".join(lines).strip("\n"))
            out.append("")
        out.append("")
    return collapse_blank("\n".join(out))


def main():
    p_pdf = os.path.join(OUT, "full_pdf.md")
    p_web = os.path.join(OUT, "full_web.md")
    pdf_text = compose("pdf")
    web_text = compose("web")
    with open(p_pdf, "w", encoding="utf-8") as f:
        f.write(pdf_text)
    with open(p_web, "w", encoding="utf-8") as f:
        f.write(web_text)
    print(f"[build] PDF 稿 {p_pdf}  {len(pdf_text)/1024:.0f} KB")
    print(f"[build] WEB 稿 {p_web}  {len(web_text)/1024:.0f} KB")
    # 残留检查
    for name, txt in (("pdf", pdf_text), ("web", web_text)):
        left = re.findall(r"\[\[([^\[\]]*)\]\]", txt)
        mdlink = re.findall(r"\[[^\]]*\]\([^)]*\.md\)", txt)
        print(f"[check] {name}: 残留 wiki 链 {len(left)}、md 链接 {len(mdlink)}")


if __name__ == "__main__":
    main()
