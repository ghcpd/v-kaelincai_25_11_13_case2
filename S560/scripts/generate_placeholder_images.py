from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import sys

def make(text, outfile):
    img = Image.new('RGB', (800, 420), color=(240,240,240))
    d = ImageDraw.Draw(img)
    try:
        f = ImageFont.truetype('DejaVuSans.ttf', 20)
    except Exception:
        f = ImageFont.load_default()
    d.text((20,20), text, fill=(30,30,30), font=f)
    img.save(outfile)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv)>1 else 'placeholder.png'
    txt = sys.argv[2] if len(sys.argv)>2 else 'Placeholder'
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    make(txt, out)
    print('Saved', out)
