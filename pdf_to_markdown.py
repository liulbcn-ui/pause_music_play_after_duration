#!/usr/bin/env python3
"""
PDF转Markdown工具：将PDF文档转换为Markdown格式，并提取图片到同目录
作者: liu liangbing
"""

import sys
from pathlib import Path


def pdf_to_markdown(pdf_path: str, output_dir: str | None = None) -> str:
    """
    将PDF转换为Markdown，并提取图片到指定目录
    :param pdf_path: PDF文件路径
    :param output_dir: 输出目录，默认与PDF同目录
    :return: 生成的Markdown文件路径
    """
    try:
        import pymupdf4llm
    except ImportError:
        print("正在安装 pymupdf4llm ...")
        import subprocess
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "pymupdf4llm",
            "-i", "http://vivo-private-pip.vivo.lan:9090",
            "--extra-index-url", "https://mirrors.aliyun.com/pypi/simple",
            "--trusted-host", "vivo-private-pip.vivo.lan"
        ])
        import pymupdf4llm

    pdf_path = Path(pdf_path).resolve()
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF文件不存在: {pdf_path}")

    out_dir = Path(output_dir) if output_dir else pdf_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / f"{pdf_path.stem}.md"

    print(f"PDF: {pdf_path}")
    print(f"输出目录: {out_dir}")

    md_text = pymupdf4llm.to_markdown(
        str(pdf_path),
        write_images=True,
        image_path=str(out_dir),
        image_format="png",
        dpi=150
    )

    md_text = md_text.replace(str(out_dir) + "/", "").replace(str(out_dir) + "\\", "")
    md_path.write_text(md_text, encoding="utf-8")
    print(f"Markdown已保存: {md_path}")

    img_count = len(list(out_dir.glob(f"{pdf_path.stem}-*.png"))) + len(list(out_dir.glob(f"{pdf_path.stem}-*.jpg")))
    if img_count > 0:
        print(f"已提取 {img_count} 张图片到 {out_dir}")

    return str(md_path)


if __name__ == "__main__":
    pdf_path = sys.argv[1] if len(sys.argv) > 1 else "/home/ubuntu/.cursor/projects/workspace/uploads/AI_______________.pdf"
    pdf_to_markdown(pdf_path)
