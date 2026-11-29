import sys,os
from PIL import Image,ImageDraw
d,out=sys.argv[1],sys.argv[2]
fs=sorted(x for x in os.listdir(d) if x.endswith('.jpg'))
cols=min(6,len(fs)); rows=(len(fs)+cols-1)//cols; w,h=270,480
S=Image.new('RGB',(cols*w,rows*(h+24)),'white'); D=ImageDraw.Draw(S)
for i,f in enumerate(fs):
    im=Image.open(os.path.join(d,f)).resize((w,h)); x,y=(i%cols)*w,(i//cols)*(h+24); S.paste(im,(x,y)); D.text((x+6,y+h+4),f,fill='black')
S.save(out,quality=88); print(out,len(fs))
