import os
from pathlib import Path

base_dir = Path('e:/AHMS')
old = 'bg-white'
new = 'bg-gray-50'

for html_path in base_dir.rglob('*.html'):
    text = html_path.read_text(encoding='utf-8')
    if old in text:
        new_text = text.replace(old, new)
        html_path.write_text(new_text, encoding='utf-8')
        print(f'Updated {html_path}')
print('All bg-white replaced with bg-gray-50')
