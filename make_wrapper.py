import tempfile
import subprocess
import sys
import os
import re

def wrap_markdown_with_html_css(input_file):
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # Разделяем YAML и тело
    if content.startswith('---'):
        parts = content.split('---', 2)
        if len(parts) >= 3:
            yaml_header = parts[1]
            body = parts[2].strip()  # Убираем лишние пробелы
        else:
            yaml_header = ""
            body = content
    else:
        yaml_header = ""
        body = content

    # Извлекаем email, title, author, date
    email = None
    title = None
    author = None
    date = None

    if 'email:' in yaml_header:
        email_match = re.search(r'email:\s*(.*)', yaml_header)
        if email_match:
            email = email_match.group(1).strip().strip('"\'')
            yaml_header = re.sub(r'\nemail:.*', '', yaml_header)

    if 'custom_title:' in yaml_header:
        title_match = re.search(r'custom_title:\s*(.*)', yaml_header)
        if title_match:
            title = title_match.group(1).strip().strip('"\'')
            yaml_header = re.sub(r'\ncustom_title:.*', '', yaml_header)

    if 'custom_author:' in yaml_header:
        author_match = re.search(r'custom_author:\s*(.*)', yaml_header)
        if author_match:
            author = author_match.group(1).strip().strip('"\'')
            yaml_header = re.sub(r'\ncustom_author:.*', '', yaml_header)

    if 'custom_date:' in yaml_header:
        date_match = re.search(r'custom_date:\s*(.*)', yaml_header)
        if date_match:
            date = date_match.group(1).strip().strip('"\'')
            yaml_header = re.sub(r'\ncustom_date:.*', '', yaml_header)

    # Формируем HTML-шапку (вне .two-column)
    header_html = f"""
<div class="one-column">
<h1>{title}</h1>
<p class="author">{author}</p>
<p class="date">{date}</p>
"""

    if email:
        header_html += f'<p class="email">{email}</p>\n'

    header_html += '</div>\n'

    # --- Начало: Разбивка на страницы и добавление разделителя ---

    # Разбиваем body на блоки по 5000 символов
    blocks = []
    start = 0
    while start < len(body):
        end = start + 5000
        if end >= len(body):
            blocks.append(body[start:])
            break
        # Пытаемся разбить по границе предложения или абзаца
        block = body[start:end]
        # Найдём последний `.`, `\n` или `#` перед end
        last_dot = block.rfind('.')
        last_newline = block.rfind('\n')
        last_header = block.rfind('\n#')
        last_pos = max(last_dot, last_newline, last_header)
        if last_pos > start:
            end = start + last_pos + 1
            block = body[start:end]
        blocks.append(block)
        start = end

    # Формируем HTML-блоки с отдельными .two-column
    html_blocks = []
    for i, block in enumerate(blocks):
        if i > 0:  # Не ставим разделитель перед первым блоком
            separator_html = '<div class="page-break"></div>\n'
            html_blocks.append(separator_html)
        # Оборачиваем каждый блок в .two-column
        html_blocks.append(f'<div class="two-column">\n{block}\n</div>')

    full_body = "\n".join(html_blocks)

    # --- Конец: Разбивка на страницы и добавление разделителя ---

    # Оборачиваем тело в div
    wrapped_body = f"""
{header_html}
{full_body}
"""

    # Формируем итоговый YAML (без email, title, author, date)
    new_yaml = yaml_header.strip()

    # Собираем обратно
    new_content = f"""---
{new_yaml}
---

{wrapped_body}
"""

    return new_content

def main():
    input_file = sys.argv[1]
    output_file = sys.argv[2]

    wrapped_content = wrap_markdown_with_html_css(input_file)

    # Временный файл
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.md', encoding='utf-8') as tmp:
        tmp.write(wrapped_content)
        tmp_path = tmp.name

    # Извлекаем название страницы из имени входного файла
    page_title = os.path.splitext(os.path.basename(input_file))[0]

    # Запускаем pandoc с --css и --metadata=title
    subprocess.run([
        'pandoc',
        tmp_path,
        '-o', output_file,
        '--standalone',
        '--to=html5',
        '--css=styles.css',
        '--metadata', f'title={page_title}'
    ])

    # Удаляем временный файл
    os.unlink(tmp_path)

    # Удаляем <hr /> из итогового HTML
    with open(output_file, 'r', encoding='utf-8') as f:
        html_content = f.read()

    # Удаляем <hr /> (можно уточнить, если нужно удалять только верхние)
    html_content = re.sub(r'<hr />\s*', '', html_content)

    # Записываем обратно
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)

if __name__ == '__main__':
    main()