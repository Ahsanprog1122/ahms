import os
from pathlib import Path
from PIL import Image

base_dir = Path('C:/Users/malik/.gemini/antigravity/brain/5bbf6ff8-9d9d-4511-8ad2-4e7f16f81a80/.user_uploaded')
image_files = [
    base_dir / 'media_1795602255793_061dad35.jpg',
    base_dir / 'media_1795602268478_eb9a584f.jpg',
    base_dir / 'media_1795602296983_074ca91d.jpg',
]

def dominant_colors(image_path, n=3):
    img = Image.open(image_path).convert('RGB')
    # Resize to speed up
    img = img.resize((150, 150))
    # Get colors (count, rgb)
    colors = img.getcolors(150*150)
    # Sort by count descending
    colors.sort(key=lambda x: x[0], reverse=True)
    # Filter out near-white (all components >250)
    filtered = [rgb for count, rgb in colors if not (rgb[0] > 250 and rgb[1] > 250 and rgb[2] > 250)]
    # Take top n
    top = filtered[:n]
    hex_vals = ['#{:02x}{:02x}{:02x}'.format(*c) for c in top]
    return hex_vals

palette = {}
for i, img_path in enumerate(image_files, start=1):
    if img_path.exists():
        palette[f'image_{i}'] = dominant_colors(img_path)
    else:
        palette[f'image_{i}'] = []

print('Extracted palette:')
for k, v in palette.items():
    print(k, v)
