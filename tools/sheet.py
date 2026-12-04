import sys; from pathlib import Path; from PIL import Image, ImageDraw
d=Path(sys.argv[1]); fs=sorted(d.glob("c*.jpg")); W,H=320,220; cols=6
sheet=Image.new("RGB",(cols*W,((len(fs)+cols-1)//cols)*(H+24)),"white"); dr=ImageDraw.Draw(sheet)
for i,f in enumerate(fs):
    try: im=Image.open(f).convert("RGB"); im.thumbnail((W,H))
    except Exception: continue
    x,y=(i%cols)*W,(i//cols)*(H+24); sheet.paste(im,(x,y)); dr.text((x+4,y+H+4),f.stem,fill="black")
sheet.save(d/"sheet.png")
