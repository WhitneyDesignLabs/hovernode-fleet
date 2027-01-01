"""Does the Pi's row-by-row version make the same inputs as the training, and give the same answers as scikit-learn?
  python net/check.py <folder with the runs>       in the folder where net/train.py left its res.pkl; needs numpy and scikit-learn
Compares whole recorded runs, row for row, and writes tests/data/nets.json, by which the tests hold the same without either library (made-up rows only)."""
import glob, json, os, pickle, random, sys
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.dirname(HERE)]; KEYS=('a','b','a2','a3'); WIN={'a':5,'b':5,'a2':3,'a3':3}; WIDE={'a':12,'b':13,'a2':12,'a3':12}
from prep import load, D
from train import inputs, LAGS
from hovernode_fleet.shadow import Inputs, Net

def made_up(n, seed=25):
    """Rows as a recording has them: distances with nothing seen (0) and no answer (-1), a turn rate that is unknown now and then."""
    r=random.Random(seed); at=[r.uniform(300,1900) for _ in range(6)]; out=[]
    for i in range(n):
        at=[min(2600,max(150,v+r.uniform(-120,120))) for v in at]
        s=[0 if (k:=r.random())<.12 or 40<=i<50 else -1 if k<.15 else r.randint(150,400) if k<.3 else round(v) for v in at]
        out.append({'s':s,'y':[None,None,900,0] if r.random()<.1 or 60<=i<75 else [0.0,round(r.uniform(-90,90),1),120,0]})
    return out

if __name__=='__main__':
    res=pickle.load(open('res.pkl','rb')); nets={k:Net(os.path.join(HERE,'models',k+'.json')) for k in KEYS}; sk={'a':res['sonar only']['net'],'b':res['sonar + turn rate']['net'],'a2':res['a2']['net'],'a3':res['a3']['net']}
    first=max(LAGS); worst=held=0
    for f in sorted(glob.glob(D+'skid4*.jsonl')):
        rows=[r for r in map(json.loads,open(f)) if r.get('k')=='row']; m,p,s,c,y=load(f); ref=inputs(s,y,True)
        live=Inputs(nets['a'].made); X=[]
        for r in rows: X.append((live.row(r),live.rate))
        ref2=inputs(s,y,False,WIN['a2']); live2=Inputs(nets['a2'].made); X2=np.array([x for r in rows if (x:=live2.row(r)) is not None]); d2=np.abs(X2-ref2[first:]).max()
        a2=max(np.abs(np.array([nets[k].out(list(x)) for x in X2])-sk[k].predict(X2)).max() for k in ('a2','a3'))
        assert all(x is None for x,_ in X[:first]) and all(x is not None for x,_ in X[first:])
        Z=np.array([[*x,rate/60 if rate is not None else np.nan] for x,rate in X[first:]]); d=np.abs(Z-ref[first:]); known=~np.isnan(y[first:,1])
        a=max(abs(np.array([nets[k].out(list(x[:12+(k=='b')])) for x in Z[known]])-sk[k].predict(Z[known][:,:12+(k=='b')])).max() for k in 'ab'); a=max(a,a2)
        print(os.path.basename(f)[6:25],len(rows),'rows; inputs apart at most: distances %.1e, rate %.1e; answers %.1e; %d rows without a heading, there the held rate is up to %.0f degrees/s from the training\'s line'
            %(max(d[:,:12].max(),d2),d[known,12].max(),a,(~known).sum(),(np.nanmax(d[~known,12])*60 if (~known).any() else 0)))
        worst=max(worst,d2,a if a>1e-9 else 0,d[:,:12].max(),d[known,12].max())
    print('ALL THE SAME to 1e-9' if worst<=1e-9 else 'NOT THE SAME')
    r=random.Random(7); X=[[r.random() for _ in range(12)]+[r.uniform(-1.5,1.5)] for _ in range(1000)]
    M=made_up(200); y=np.array([[np.nan if v is None else v for v in q['y']] for q in M],float); ref=inputs(np.array([q["s"] for q in M],float),y,True)
    out={'_note':'written by net/check.py: what scikit-learn answers to 1000 rows from random.Random(7), and what net/train.py makes of the made-up recording in it','sha256':{k:n.sha for k,n in nets.items()},
        'answers':{k:[[round(float(v),9) for v in q] for q in sk[k].predict(np.array(X)[:,:WIDE[k]])] for k in KEYS},'rows':M,'inputs':[[round(float(v),12) for v in q] for q in ref[first:]],'inputs_a2':[[round(float(v),12) for v in q] for q in inputs(np.array([q['s'] for q in M],float),y,False,WIN['a2'])[first:]]}
    json.dump(out,open(os.path.join(os.path.dirname(HERE),'tests','data','nets.json'),'w',newline='\n'),separators=(',',':'))
