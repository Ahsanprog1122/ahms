import os
from pathlib import Path
from PIL import Image

# Paths
base_dir = Path('e:/AHMS')
input_path = base_dir / 'static' / 'images' / 'wealthwatch_logo.jpg'
output_path = base_dir / 'static' / 'images' / 'wealthwatch_logo.png'

# Open image and ensure RGBA
im = Image.open(input_path).convert('RGBA')

# Remove white background (make transparent)
datas = im.getdata()
newData = []
for item in datas:
    # if pixel is white (or near white) make it transparent
    if item[0] > 250 and item[1] > 250 and item[2] > 250:
        newData.append((255, 255, 255, 0))
    else:
        newData.append(item)
im.putdata(newData)

# Crop to content (remove fully transparent border)
# getbbox works on alpha channel
bbox = im.getbbox()
if bbox:
    im = im.crop(bbox)

# Resize to 48x48 preserving aspect ratio, then pad if needed
size = (48, 48)
im = im.resize(size, Image.Resampling.LANCZOS)

# Save as PNG with transparency
im.save(output_path, 'PNG')
print(f'Processed logo saved to {output_path}')
