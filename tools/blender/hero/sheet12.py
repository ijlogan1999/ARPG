import sys
from PIL import Image
A="C:/Users/ijlog/Documents/ARPG/hero/work/t/"; pre=sys.argv[1]
n="bound column slung gown halved frame apron inverness veil tails duster shawl".split()
ims=[Image.open(A+f"{pre}_{k}.png").convert("RGB") for k in n]; w,h=ims[0].size
S=Image.new("RGB",(w*6,h*2)); [S.paste(i,((k%6)*w,(k//6)*h)) for k,i in enumerate(ims)]; S.save(A+pre+"all.png"); print(S.size)
