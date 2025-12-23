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
            body = parts[2]
        else:
            yaml_header = ""
            body = content
    else:
        yaml_header = ""
        body = content

    # Извлекаем email и добавляем как subtitle
    email = None
    if 'email:' in yaml_header:
        email_match = re.search(r'email:\s*(.*)', yaml_header)
        if email_match:
            email = email_match.group(1).strip().strip('"\'')
            yaml_header = re.sub(r'\nemail:.*', '', yaml_header)

    # Оборачиваем тело в div
    wrapped_body = f"""
<div class="two-column">
{body}
</div>
"""

    # Формируем итоговый YAML
    new_yaml = yaml_header.strip()
    if email:
        new_yaml += f"\nsubtitle: '{email}'"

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
    css_content = """body {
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
p.subtitle {
  text-align: center;
  margin-bottom: 20px;
}
.two-column {
  columns: 2;
  column-gap: 2em;
  text-align: justify;
}
h2 {
  margin-top: 2em;
}
"""

    css_file = 'styles.css'
    with open(css_file, 'w', encoding='utf-8') as f:
        f.write(css_content)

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

if __name__ == '__main__':
    main()