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

    # Оборачиваем тело в div
    wrapped_body = f"""
{header_html}
<div class="two-column">
{body}
</div>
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

    # CSS-файл
    css_file = 'styles.css'
    with open(css_file, 'w', encoding='utf-8') as f:
        f.write("""
body {
  font-family: Arial, sans-serif;
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
  line-height: 1.6;
}
h1 {
  text-align: center;
  font-size: 2em;
  font-weight: bold;
  margin-bottom: 10px;
}
p.author {
  text-align: center;
  font-size: 1.2em;
  margin-bottom: 10px;
}
p.date {
  text-align: center;
  font-style: italic;
  margin-bottom: 10px;
}
p.email {
  text-align: center;
  margin-bottom: 20px;
}
.one-column {
  columns: 1;
  column-gap: 0;
}
.two-column {
  columns: 2;
  column-gap: 2em;
  text-align: justify;
}
h2 {
  margin-top: 2em;
}
""")

    # Запускаем pandoc с --css
    subprocess.run([
        'pandoc',
        tmp_path,
        '-o', output_file,
        '--standalone',
        '--to=html5',
        '--css=styles.css'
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