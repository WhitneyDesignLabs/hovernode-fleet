import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import FancyBboxPatch, Circle
C,R=10,24
mx=lambda x: 11-x
L=["TX","RX","1","2","3","4","5","6","7"]; Rr=["5V","GND","3V3","13","12","11","10","9","8"]
RED,BLK,WHT="#d62828","#111111","#ffffff"
W=[ # name, colour, style, path (parts-side coords), stage
 ("3V3",RED,"-",[(8,3),(7,3),(7,12)],2),
 ("3V3",RED,"-",[(7,11.0),(1,11.0),(1,12)],1),
 ("3V3",RED,"-",[(8,3),(7,3),(7,11.0)],1),
 ("GND",BLK,"-",[(8,2),(8.5,2),(8.5,11.5),(4,11.5),(4,12)],1),
 ("GND",BLK,"-",[(8.5,11.5),(8,11.5),(8,12),(8,16)],2),
 ("5V",RED,"--",[(8,1),(7.4,1),(7.4,15.5),(7,15.5),(7,16)],2),
 ("Trig L  GPIO1",WHT,"-",[(2,3),(1.4,3),(1.4,10.5),(2,10.5),(2,12)],1),
 ("Echo FL  GPIO5",WHT,"-",[(2,7),(3,7),(3,12)],1),
 ("Trig C  GPIO2",WHT,"-",[(2,4),(4.6,4),(4.6,14.6),(2,14.6),(2,16)],2),
 ("Trig R  GPIO4",WHT,"-",[(2,6),(4.9,6),(4.9,18.6),(2,18.6),(2,20)],2),
 ("Echo FC  GPIO6",WHT,"-",[(2,8),(5.2,8),(5.2,15.0),(3,15.0),(3,16)],2),
 ("Echo FR  GPIO7",WHT,"-",[(2,9),(5.5,9),(5.5,19.0),(3,19.0),(3,20)],2),
 ("Echo RL  GPIO8",WHT,"-",[(8,9),(6.4,9),(6.4,14.0),(3,14.0),(3,13)],2),
 ("Echo RC  GPIO9",WHT,"-",[(8,8),(6.1,8),(6.1,18.0),(3,18.0),(3,17)],2),
 ("Echo RR  GPIO10",WHT,"-",[(8,7),(5.8,7),(5.8,22.0),(3,22.0),(3,21)],2),
 ("SCL  GPIO12",WHT,"-",[(8,5),(9,5),(9,12)],2),
 ("SDA  GPIO11",WHT,"-",[(8,6),(10,6),(10,12)],2),
 ("RX to Pi pin 8",WHT,"-",[(2,2),(2.6,1.5),(9.5,1.5),(9.5,14.6),(9,14.6),(9,16)],2),
 ("TX to Pi pin 10",WHT,"-",[(2,1),(2.6,0.6),(10.4,0.6),(10.4,14.9),(10,14.9),(10,16)],2),
]
def draw(stage,fn,title):
    fig,ax=plt.subplots(figsize=(9.6,15.5),dpi=130)
    ax.set_xlim(-6.4,C+7.4); ax.set_ylim(R+3.0,-2.8); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(FancyBboxPatch((0.3,0.3),C+0.4,R+0.4,boxstyle="round,pad=0.1,rounding_size=0.3",fc="#b9a877",ec="#6b5d33",lw=1.5))
    for c in range(1,C+1):
        for r in range(1,R+1):
            ax.add_patch(Circle((mx(c),r),0.14,fc="#e8d9a8",ec="#8a7a4a",lw=0.6))
    for c in range(1,C+1): ax.text(mx(c),-0.3,str(c),ha="center",va="center",fontsize=8,color="#333")
    for r in range(1,R+1): ax.text(11.0,r,str(r),ha="left",va="center",fontsize=8,color="#333")
    ax.text(5.5,-1.0,"column (mirrored: column 1 is on the RIGHT)",ha="center",fontsize=8.5,color="#333")
    ax.text(-0.2,1,"USB-C\nend",ha="right",va="center",fontsize=7.5,color="#333",style="italic")
    # pads in use
    for i,(a,b) in enumerate(zip(L,Rr)):
        r=i+1
        ax.add_patch(Circle((mx(2),r),0.27,fc="#c9c9c9",ec="k",lw=0.8)); ax.text(mx(2)+0.5,r-0.33,a,va="center",ha="center",fontsize=6.5,weight="bold",zorder=9,bbox=dict(fc="#fff",ec="none",pad=0.6,alpha=0.9))
        ax.add_patch(Circle((mx(8),r),0.27,fc="#c9c9c9",ec="k",lw=0.8)); ax.text(mx(8)-0.5,r-0.33,b,va="center",ha="center",fontsize=6.5,weight="bold",zorder=9,bbox=dict(fc="#fff",ec="none",pad=0.6,alpha=0.9))
    hdrs=[(1,12,"FL"),(1,13,"RL"),(1,16,"FC"),(1,17,"RC"),(1,20,"FR"),(1,21,"RR"),(7,12,"GYRO"),(7,16,"Pi")]
    for c0,r,n in hdrs:
        if stage==1 and n!="FL": 
            for i in range(4): ax.add_patch(Circle((mx(c0+i),r),0.24,fc="none",ec="#555",lw=0.8,ls=":"))
        else:
            for i in range(4): ax.add_patch(Circle((mx(c0+i),r),0.27,fc="#c9c9c9",ec="k",lw=0.8))
        if c0==1: ax.text(mx(1)+1.75,r,n,ha="left",va="center",fontsize=9,weight="bold")
        else: ax.text(mx(10)-0.9,r,n,ha="right",va="center",fontsize=9,weight="bold")
    # buses
    for c,lab in ((1,"VCC bus"),(4,"GND bus")):
        ax.plot([mx(c)]*2,[12,23],color="#8d8d8d",lw=6,solid_capstyle="round",zorder=3)
        ax.text(mx(c),24.2,lab+"\n(bare wire)",ha="center",va="top",fontsize=6.5)
    ax.add_patch(Circle((mx(1),23),0.22,fc=RED,ec="k")); ax.add_patch(Circle((mx(4),23),0.22,fc=BLK,ec="w"))
    ax.text(mx(2.5),23,"cap",ha="center",va="center",fontsize=7)
    prs=[12] if stage==1 else [12,16,20]
    if stage==2:
        for r in prs: ax.plot([mx(2)]*2,[r,r+1],color="#8d8d8d",lw=6,solid_capstyle="round",zorder=3)
    for name,col,ls,path,st in W:
        if st>stage: continue
        xs=[mx(p[0]) for p in path]; ys=[p[1] for p in path]
        ln,=ax.plot(xs,ys,color=col,lw=2.6 if col!=WHT else 2.2,ls=ls,solid_joinstyle="round",zorder=6)
        if col==WHT: ln.set_path_effects([pe.Stroke(linewidth=4.2,foreground="#222"),pe.Normal()])
        elif col==BLK: ln.set_path_effects([pe.Stroke(linewidth=4.0,foreground="#e8d9a8"),pe.Normal()])
    ax.text(5.5,-2.2,title,ha="center",fontsize=11,weight="bold")
    ax.text(5.5,25.7,"RED = 3.3 V (dashed red = 5 V to the Pi header)   BLACK = ground   WHITE = signal",ha="center",fontsize=8.5)
    ax.text(5.5,26.4,"Thick grey = bare bus wire or solder bridge.  Column 3 (Echo) is never bridged.",ha="center",fontsize=8.5)
    ax.text(5.5,27.1,"Sensor lead as it comes: yellow VCC, red Trig, green Echo, black GND.",ha="center",fontsize=8.5)
    fig.savefig(fn,bbox_inches="tight",facecolor="white")
draw(1,"sonar-board-layout-1-underside-stage-1.png","Sonar board, UNDERSIDE, stage 1: first sensor (4 wires + 2 bus wires)")
draw(2,"sonar-board-layout-1-underside-full.png","Sonar board, UNDERSIDE, all 19 wires")
