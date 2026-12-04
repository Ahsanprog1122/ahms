import os
from pathlib import Path
from PIL import Image
from collections import Counter

# Paths to uploaded design images
base_dir = Path('C:/Users/malik/.gemini/antigravity/brain/5bbf6ff8-9d9d-4511-8ad2-4e7f16f81a80/.user_uploaded')
images = [
    base_dir / 'media_1795601967303_37291232.jpg',
    base_dir / 'media_1795601989009_24d31320.jpg',
    base_dir / 'media_1795602020135_18054528.jpg',
]

def dominant_color(img_path, num_colors=5):
    img = Image.open(img_path).convert('RGB')
    # Resize to speed up
    img = img.resize((150, 150))
    # Get colors
    colors = img.getcolors(150*150)
    # Sort by count
    colors = sorted(colors, key=lambda x: x[0], reverse=True)
    # Return top colors as hex
    hex_colors = []
    for count, rgb in colors[:num_colors]:
        hex_colors.append('#{:02x}{:02x}{:02x}'.format(*rgb))
    return hex_colors

palette = {}
for idx, img_path in enumerate(images, start=1):
    if img_path.exists():
        palette[f'image_{idx}'] = dominant_color(img_path)
    else:
        palette[f'image_{idx}'] = []

print('Extracted palette:')
for k, v in palette.items():
    print(k, v)
