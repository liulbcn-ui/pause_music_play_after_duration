#!/usr/bin/env python3
"""
PDF 转 Markdown 转换工具
提取 PDF 中的文本和图片，生成 Markdown 文档
"""

import fitz
import os
import re
from pathlib import Path


def extract_images_from_pdf(pdf_path: str, output_dir: str) -> list[str]:
    """从 PDF 中提取所有图片，保存到指定目录，返回图片文件名列表"""
    image_paths = []
    doc = fitz.open(pdf_path)
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        image_list = page.get_images()
        
        for img_idx, img in enumerate(image_list):
            xref = img[0]
            try:
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                image_ext = base_image["ext"]
                
                # 跳过过小的图片（可能是图标或装饰）
                if len(image_bytes) < 500:
                    continue
                    
                filename = f"image_page{page_num + 1}_{img_idx + 1}.{image_ext}"
                filepath = os.path.join(output_dir, filename)
                
                with open(filepath, "wb") as f:
                    f.write(image_bytes)
                image_paths.append(filename)
            except Exception as e:
                print(f"跳过图片 xref={xref}: {e}")
    
    doc.close()
    return image_paths


def text_to_markdown(text: str) -> str:
    """将提取的文本格式化为 Markdown"""
    lines = text.split('\n')
    result = []
    in_table = False
    table_rows = []
    
    for i, line in enumerate(lines):
        stripped = line.strip()
        
        # 跳过页眉页脚
        if '©2026 by COMAP' in stripped or '--' in stripped and 'of' in stripped:
            continue
            
        # 处理空行
        if not stripped:
            if in_table and table_rows:
                result.append(format_table(table_rows))
                table_rows = []
                in_table = False
            result.append('')
            continue
        
        # 检测表格（包含制表符或多列结构）
        if '\t' in line and not stripped.startswith('•') and not stripped.startswith('o') and not stripped.startswith('a.'):
            in_table = True
            row = [cell.strip() for cell in line.split('\t')]
            table_rows.append(row)
            continue
        else:
            if in_table and table_rows:
                result.append(format_table(table_rows))
                table_rows = []
                in_table = False
        
        # 一级标题
        if stripped.startswith('2026 MCM') or stripped == 'Problem C: Data With The Stars':
            result.append(f"\n# {stripped}\n")
            continue
            
        # 二级标题
        if stripped.startswith('Appendix:') or stripped.startswith('Table ') or 'Data Description' in stripped:
            result.append(f"\n## {stripped}\n")
            continue
            
        # 三级标题（如 COMBINED BY RANK）
        if re.match(r'^\d+\.\s+[A-Z][A-Z\s]+\(', stripped):
            result.append(f"\n### {stripped}\n")
            continue
            
        # 列表项
        if stripped.startswith('•'):
            result.append(f"- {stripped[1:].strip()}")
            continue
        if stripped.startswith('o '):
            result.append(f"  - {stripped[2:].strip()}")
            continue
        if re.match(r'^[▪]\s', stripped):
            result.append(f"    - {stripped[1:].strip()}")
            continue
            
        # 带字母的列表
        if re.match(r'^[a-z]\.\s', stripped):
            result.append(f"  - {stripped}")
            continue
            
        # 数字列表
        if re.match(r'^\d+\.\s', stripped) and 'Table' not in stripped:
            result.append(stripped)
            continue
            
        # 普通段落
        result.append(stripped)
    
    if in_table and table_rows:
        result.append(format_table(table_rows))
    
    return '\n'.join(result).strip()


def format_table(rows: list[list[str]]) -> str:
    """将表格行格式化为 Markdown 表格"""
    if not rows:
        return ''
    
    # 清理合并单元格的换行
    clean_rows = []
    for row in rows:
        clean_row = [cell.replace('\n', ' ').strip() for cell in row]
        clean_rows.append(clean_row)
    
    # 确定列数
    max_cols = max(len(r) for r in clean_rows)
    for row in clean_rows:
        while len(row) < max_cols:
            row.append('')
    
    # 生成 Markdown 表格
    md_lines = []
    for i, row in enumerate(clean_rows):
        md_lines.append('| ' + ' | '.join(row) + ' |')
        if i == 0:
            md_lines.append('|' + '|'.join(['---'] * max_cols) + '|')
    
    return '\n'.join(md_lines)


def convert_pdf_to_markdown(pdf_path: str, output_dir: str = None) -> tuple[str, list[str]]:
    """
    将 PDF 转换为 Markdown
    返回: (markdown_file_path, image_paths)
    """
    pdf_path = os.path.abspath(pdf_path)
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF 文件不存在: {pdf_path}")
    
    if output_dir is None:
        output_dir = os.path.dirname(pdf_path)
    output_dir = os.path.abspath(output_dir)
    os.makedirs(output_dir, exist_ok=True)
    
    # 提取图片
    image_paths = extract_images_from_pdf(pdf_path, output_dir)
    print(f"提取了 {len(image_paths)} 张图片")
    
    # 提取文本
    doc = fitz.open(pdf_path)
    full_text = ""
    for page in doc:
        full_text += page.get_text()
    doc.close()
    
    # 转换为 Markdown
    markdown_content = text_to_markdown(full_text)
    
    # 在文档中插入图片引用（如果有图片）
    if image_paths:
        images_section = "\n\n## 文档中的图片\n\n"
        for img in image_paths:
            images_section += f"![{img}]({img})\n\n"
        markdown_content += images_section
    
    # 保存 Markdown 文件
    base_name = Path(pdf_path).stem
    md_path = os.path.join(output_dir, f"{base_name}.md")
    
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(markdown_content)
    
    print(f"Markdown 已保存: {md_path}")
    return md_path, image_paths


if __name__ == "__main__":
    import sys
    
    pdf_file = sys.argv[1] if len(sys.argv) > 1 else "/home/ubuntu/.cursor/projects/workspace/uploads/2026_MCM_Problem_C.pdf"
    output_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(pdf_file)
    
    convert_pdf_to_markdown(pdf_file, output_dir)
