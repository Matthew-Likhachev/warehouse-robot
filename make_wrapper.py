import tempfile
import subprocess
import sys
import os
import re
import webbrowser
def wrap_markdown_with_html_css(input_file):
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # === ШАГ 1: Обработка ::center:: и ::one-column:: (до всего остального) ===
    import re

    # ::center:: ... ::end:: → <div class="center-block">
    content = re.sub(
        r'::center::\s*(.*?)\s*::end::',
        lambda m: f'<div class="center-block">\n{m.group(1).strip()}\n</div>',
        content,
        flags=re.DOTALL
    )

    # ::one-column:: ... ::end:: → <div class="one-column-block">
    content = re.sub(
        r'::one-column::\s*(.*?)\s*::end::',
        lambda m: f'<div class="one-column-block">\n{m.group(1).strip()}\n</div>',
        content,
        flags=re.DOTALL
    )

    # === ШАГ 2: Разбор YAML ===
    if content.startswith('---'):
        parts = content.split('---', 2)
        if len(parts) >= 3:
            yaml_header = parts[1]
            body = parts[2].strip()
        else:
            yaml_header = ""
            body = content
    else:
        yaml_header = ""
        body = content

    # === ШАГ 3: Извлечение метаданных (email, title и т.д.) ===
    email = title = author = date = None
    for line in yaml_header.splitlines():
        if line.startswith('email:'):
            email = re.search(r'email:\s*(.*)', line).group(1).strip().strip('"\'')
        elif line.startswith('custom_title:'):
            title = re.search(r'custom_title:\s*(.*)', line).group(1).strip().strip('"\'')
        elif line.startswith('custom_author:'):
            author = re.search(r'custom_author:\s*(.*)', line).group(1).strip().strip('"\'')
        elif line.startswith('custom_date:'):
            date = re.search(r'custom_date:\s*(.*)', line).group(1).strip().strip('"\'')

    # === ШАГ 4: Формирование шапки ===
    header_html = f"""
<div class="one-column">
<h1>{title}</h1>
<p class="author">{author}</p>
<p class="date">{date}</p>
"""
    if email:
        header_html += f'<p class="email">{email}</p>\n'
    header_html += '</div>\n'

    # === ШАГ 5: Разбивка body на "страницы", но с учётом one-column-block ===
    # Ищем все one-column-block и разбиваем текст на сегменты: [текст, one-col, текст, ...]
    segments = []
    last_end = 0
    # Находим все <div class="one-column-block">...</div>
    pattern = r'(<div class="one-column-block">.*?</div>)'
    for match in re.finditer(pattern, body, flags=re.DOTALL):
        # Добавляем обычный текст до блока
        if match.start() > last_end:
            segments.append(('text', body[last_end:match.start()].strip()))
        # Добавляем one-column-block
        segments.append(('one-column', match.group(1)))
        last_end = match.end()
    # Добавляем остаток
    if last_end < len(body):
        segments.append(('text', body[last_end:].strip()))

    # === ШАГ 6: Разбиваем ТОЛЬКО текстовые сегменты на страницы по 5000 символов ===
    final_blocks = []
    for seg_type, seg_content in segments:
        if seg_type == 'text' and seg_content:
            # Разбиваем текст на блоки по ~5000 символов
            start = 0
            while start < len(seg_content):
                end = min(start + 5000, len(seg_content))
                block = seg_content[start:end]
                # Пытаемся разбить по границе абзаца
                if end < len(seg_content):
                    last_newline = block.rfind('\n\n')
                    if last_newline != -1:
                        end = start + last_newline + 2
                        block = seg_content[start:end]
                final_blocks.append(('two-column', block))
                start = end
        elif seg_type == 'one-column':
            final_blocks.append(('one-column', seg_content))

    # === ШАГ 7: Формируем HTML ===
    html_parts = [header_html]
    for i, (block_type, block_content) in enumerate(final_blocks):
        if block_type == 'two-column':
            html_parts.append(f'<div class="two-column">\n{block_content}\n</div>')
        elif block_type == 'one-column':
            html_parts.append(block_content)  # уже обёрнут в <div class="one-column-block">

        # Добавляем разделитель (кроме после последнего блока)
        if i < len(final_blocks) - 1:
            html_parts.append('<div class="page-break"></div>\n')

    wrapped_body = "\n".join(html_parts)

    # === ШАГ 8: Собираем финальный Markdown для pandoc ===
    new_content = f"""---
{yaml_header.strip()}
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

    # Открываем в браузере
    webbrowser.open('file://' + os.path.abspath(output_file))

if __name__ == '__main__':
    main()