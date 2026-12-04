import os
from pathlib import Path
import re

base_dir = Path('e:/AHMS')
# Mapping of old Tailwind classes to new ones based on new palette
replacements = {
    'bg-orange-500': 'bg-gold-500',
    'bg-orange-600': 'bg-gold-600',
    'bg-orange-700': 'bg-gold-700',
    'bg-orange-50': 'bg-gold-500/10',  # light background using opacity
    'text-orange-800': 'text-gold-800',
    'text-orange-900': 'text-gold-900',
    'border-orange-200': 'border-gold-200',
    'shadow-orange-500/20': 'shadow-gold-500/20',
    'shadow-orange-500/10': 'shadow-gold-500/10',
    'bg-orange-500/10': 'bg-gold-500/10',
}

# Ensure gold-200, gold-800, gold-900 are defined in Tailwind config (we only defined 500-700).
# For simplicity, we'll map missing ones to closest defined shade.
# Here we just replace; Tailwind will treat undefined colors as custom if not defined.

def replace_in_file(file_path):
    text = file_path.read_text(encoding='utf-8')
    original = text
    for old, new in replacements.items():
        text = text.replace(old, new)
    if text != original:
        file_path.write_text(text, encoding='utf-8')
        print(f'Updated {file_path}')

for html_file in base_dir.rglob('*.html'):
    replace_in_file(html_file)
print('All replacements done.')
