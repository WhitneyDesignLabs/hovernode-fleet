import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle
C,R=10,24
fig,ax=plt.subplots(figsize=(9.2,15.5),dpi=130)
ax.set_xlim(-6.2,C+7.2); ax.set_ylim(R+2.2,-2.6); ax.set_aspect("equal"); ax.axis("off")
ax.add_patch(FancyBboxPatch((0.3,0.3),C+0.4,R+0.4,boxstyle="round,pad=0.1,rounding_size=0.3",fc="#e9dfc4",ec="#8a7a4a",lw=1.5))
for c in range(1,C+1):
    for r in range(1,R+1):
        ax.add_patch(Circle((c,r),0.13,fc="#fff",ec="#b9a66b",lw=0.6))
for c in range(1,C+1): ax.text(c,-0.25,str(c),ha="center",va="center",fontsize=8,color="#555")
for r in range(1,R+1): ax.text(0.05,r,str(r),ha="right",va="center",fontsize=8,color="#555")
ax.text(5.5,-1.0,"column",ha="center",fontsize=8,color="#555"); ax.text(0.05,-0.25,"row",ha="right",va="center",fontsize=7,color="#555")
# chip
ax.add_patch(Rectangle((1.5,0.5),7,9,fc="#2b2f36",ec="k",alpha=0.88))
ax.add_patch(Rectangle((4.1,-0.35),1.8,1.1,fc="#b8bcc4",ec="k")); ax.text(5,0.2,"USB-C",ha="center",va="center",fontsize=7)
ax.text(5,5,"ESP32-S3\nSuperMini\nin two 1x9\nsocket strips\n(chip side up)",ha="center",va="center",color="w",fontsize=8.5)
L=["TX","RX","1","2","3","4","5","6","7"]; Rr=["5V","GND","3V3","13","12","11","10","9","8"]
used={"1":"#e0872b","2":"#e0872b","4":"#e0872b","5":"#2e8b57","6":"#2e8b57","7":"#2e8b57","8":"#2e8b57","9":"#2e8b57","10":"#2e8b57","11":"#7a52c7","12":"#7a52c7","3V3":"#d23c3c","GND":"#222","5V":"#c2185b","TX":"#1565c0","RX":"#1565c0","3":"#999","13":"#999"}
for i,(a,b) in enumerate(zip(L,Rr)):
    r=i+1
    ax.add_patch(Circle((2,r),0.3,fc=used[a],ec="w",lw=0.8)); ax.text(2.55,r,a,color="w",va="center",fontsize=7.5,weight="bold")
    ax.add_patch(Circle((8,r),0.3,fc=used[b],ec="w",lw=0.8)); ax.text(7.45,r,b,color="w",va="center",ha="right",fontsize=7.5,weight="bold")
def hdr(c0,r,labels,cols,name,side):
    ax.add_patch(Rectangle((c0-0.45,r-0.42),4-0.1,0.84,fc="#1b1b1b",ec="k"))
    for i,col in enumerate(cols):
        ax.add_patch(Circle((c0+i,r),0.27,fc=col,ec="w",lw=0.8))
    if side=="L": ax.text(-0.55,r,name,ha="right",va="center",fontsize=9,weight="bold")
    else: ax.text(c0+4.0,r,name,ha="left",va="center",fontsize=9,weight="bold")
red,org,grn,blk,pur,mag,blu="#d23c3c","#e0872b","#2e8b57","#222","#7a52c7","#c2185b","#1565c0"
S=[red,org,grn,blk]
for r,n in [(12,"FL  front left"),(13,"RL  rear left"),(16,"FC  front centre"),(17,"RC  rear centre"),(20,"FR  front right"),(21,"RR  rear right")]:
    hdr(1,r,"",S,n,"L")
for r in (12,16,20):
    for c in (1,2,4):
        ax.plot([c,c],[r,r+1],color="#c9c9c9",lw=5,solid_capstyle="round",zorder=5)
        ax.plot([c,c],[r,r+1],color=[red,org,None,blk][c-1],lw=2,zorder=6)
hdr(7,12,"",[red,blk,pur,pur],"GYRO (later)","R")
hdr(7,16,"",[mag,blk,blu,blu],"to the Pi","R")
# cap
ax.add_patch(Circle((2.5,23),0.95,fc="#3a4a7a",ec="k")); ax.text(2.5,23,"C1\n100 µF",ha="center",va="center",color="w",fontsize=6.5)
ax.add_patch(Circle((1,23),0.22,fc=red,ec="w")); ax.add_patch(Circle((4,23),0.22,fc=blk,ec="w"))
ax.text(0.55,23.75,"+",fontsize=11,weight="bold",color=red,ha="center"); ax.text(4.45,23.75,"−",fontsize=12,weight="bold",ha="center")
# column captions
for c,t,col in [(1,"VCC",red),(2,"Trig",org),(3,"Echo",grn),(4,"GND",blk)]:
    ax.text(c,10.9,t,rotation=90,ha="center",va="bottom",fontsize=7.5,color=col,weight="bold")
for c,t,col in [(7,"3V3",red),(8,"GND",blk),(9,"SCL",pur),(10,"SDA",pur)]:
    ax.text(c,10.9,t,rotation=90,ha="center",va="bottom",fontsize=7.5,color=col,weight="bold")
for c,t,col in [(7,"5V",mag),(8,"GND",blk),(9,"Pi pin 8",blu),(10,"Pi pin 10",blu)]:
    ax.text(c,15.15,t,rotation=90,ha="center",va="bottom",fontsize=7,color=col,weight="bold")
ax.text(5.5,-2.1,"Sonar board, layout 1 (PARTS SIDE, looking down)   3 x 7 cm perfboard, 10 x 24 holes",ha="center",fontsize=11,weight="bold")
ax.text(5.5,25.6,"Grey bars: solder bridges between the two headers of a pair (VCC, Trig, GND). Echo pins are NOT bridged.",ha="center",fontsize=8)
ax.text(5.5,26.3,"Chip pin colours: orange Trig, green Echo, purple gyro, blue serial, grey unused (GPIO3: leave empty).",ha="center",fontsize=8)
fig.savefig("sonar-board-layout-1-parts-side.png",bbox_inches="tight",facecolor="white")
