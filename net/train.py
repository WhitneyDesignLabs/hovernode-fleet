"""The small nets (chat, 31 Dec 2026):  python net/train.py <folder with the runs and runs.jsonl> [<folder with the runs a net steered>]      needs numpy and scikit-learn
Prints how well they do on the runs held back, and writes them to net/models/a.json, b.json (Task 25) and a2.json (Task 26): the Pi reads those
(hovernode_fleet/shadow.py) and needs neither library. inputs() below is the reference for how the inputs are made.
A and B: runs marked "shadow" in the list are left out. A2: as A, but the middle of the last 3 rows, aiming at the stick 5 rows after the inputs' row, and
trained on every clockwise run that is no shadow run and on the shadow runs with recoveries; the normal shadow runs are held back.
A3 (Task 27), only with the second folder: A2's rows and, from the runs in which a net steered, every row in which Scott drives and moves a stick."""
import numpy as np, glob, os, json, sys
from prep import load, D
from sklearn.neural_network import MLPRegressor
from sklearn.metrics import r2_score
LAGS=[0,3,6,10]            # rows back (10 rows a second)
SENSORS=(0,1,2); WINDOW=5; FAR=2000.; RATE=60.; TEST_RUN='11-02-22'; WINDOW2=3; AHEAD2=5; STICK_US=20; HARD=0.6; HERE=os.path.dirname(os.path.abspath(__file__))
def causal_med(a,k=WINDOW):
    a=a.astype(float).copy(); a[a<=0]=np.nan; out=np.empty(len(a))
    for i in range(len(a)):
        w=a[max(0,i-k+1):i+1]; w=w[~np.isnan(w)]
        out[i]=np.median(w) if len(w) else FAR
    return np.clip(out,0,FAR)/FAR
def inputs(s, y, gyro=False, window=WINDOW):
    """The inputs of every row of a run. The first max(LAGS) rows are not good: np.roll brings the run's end round into them."""
    F=np.stack([causal_med(s[:,j],window) for j in SENSORS],1)
    cols=[np.roll(F,l,axis=0) for l in LAGS]
    if gyro:
        r=y[:,1].copy()
        idx=np.arange(len(r)); ok=~np.isnan(r); r=np.interp(idx,idx[ok],r[ok])     # across rows without a heading; the Pi cannot see ahead and holds the last one
        cols.append((r/RATE)[:,None])
    return np.concatenate(cols,1)
def feats(f, gyro=False, window=WINDOW, ahead=0):
    """The lap part of a run. ahead: the target is the stick this many rows after the inputs' row; the last ones have none."""
    m,p,s,c,y=load(f); h=y[:,0]
    i0=int(np.nanargmax(h)); i1=int(np.nanargmin(h))
    if i1<i0: i0,i1=i1,i0                     # counter-clockwise runs
    X=inputs(s,y,gyro,window); Y=np.stack([(c[:,0]-1500)/500.,(c[:,1]-1500)/500.],1)
    sl=slice(max(i0,max(LAGS)),i1)
    n=len(X[sl])-ahead
    return X[sl][:n],Y[sl][ahead:],m[sl][:n]
def his(f, window=WINDOW2, ahead=AHEAD2):
    """Of a run in which a net steered: the rows from which on to their target, `ahead` rows on, Scott alone had the wheels, and a stick was moved at the target."""
    rows=[r for r in map(json.loads,open(f)) if r.get('k')=='row']; m,p,s,c,y=load(f)
    scott=np.array([bool(r.get('by')) and r['by'][0]=='scott' for r in rows]); moved=(np.abs(c[:,:2]-1500)>STICK_US).any(1)
    at=np.array([i for i in range(max(LAGS),len(rows)-ahead) if scott[i:i+ahead+1].all() and moved[i+ahead]])
    return inputs(s,y,False,window)[at],(c[at+ahead,:2]-1500)/500.
def export(letter, r, gyro, trained, test, window=WINDOW, ahead=0):
    """One net as the Pi reads it. json writes each number so that reading it gives the same number again."""
    net=r['net']; assert net.activation=='tanh' and net.out_activation_=='identity'
    words=['the front left, front centre and front right distance sensors, in this order',
           'each one: the middle of the valid readings among the last %d rows, this row included (0 and -1 are not valid); none valid: %g mm; at most %g mm; divided by %g'%(window,FAR,FAR,FAR),
           'those three from this row and from %d, %d and %d rows ago (10 rows a second): numbers 1 to %d'%(*LAGS[1:],len(LAGS)*len(SENSORS))]
    if gyro: words.append('number 13: the turn rate of this row in degrees a second, + to the left, divided by %g; where the heading is unknown the last known rate'%RATE)
    d=dict(net=letter,name='three front sonars and their last second'+(' and the turn rate' if gyro else ''),trained_on=[os.path.basename(f) for f in trained],rows=r['n_train'],held_back=os.path.basename(test) if isinstance(test,str) else [os.path.basename(f) for f in test],
        steering_error=round(float(r['mae'][0]),4),throttle_error=round(float(r['mae'][1]),4),inputs_in_words=words,
        inputs=dict(sensors=list(SENSORS),window_rows=window,far_mm=FAR,lags_rows=LAGS,rows_a_second=10,rate_divided_by=RATE if gyro else None),
        outputs='steering, then throttle: (stick in us - 1500) / 500, so -1 to 1; steering + is to the right'+('; the stick %d rows after the inputs\' row'%ahead if ahead else ''),activation='tanh, the last layer plain',
        layers=[dict(weights=w.T.tolist(),bias=b.tolist()) for w,b in zip(net.coefs_,net.intercepts_)],layers_in_words='weights: one line for each cell of the layer, one number in it for each input')
    os.makedirs(os.path.join(HERE,'models'),exist_ok=True)
    with open(os.path.join(HERE,'models',letter+'.json'),'w',encoding='utf-8',newline='\n') as o: json.dump(d,o,indent=1); o.write('\n')
def late(net, stick, most=15):
    """How many rows the net's curve must be moved to fit the stick of the same moment best; + is: the net is late."""
    err={k:np.mean((net[max(0,k):len(net)+min(0,k)]-stick[max(0,-k):len(stick)-max(0,k)])**2) for k in range(-most,most+1)}
    return min(err,key=err.get)
def fit(X, Y): return MLPRegressor(hidden_layer_sizes=(24,24),activation='tanh',alpha=1e-3,max_iter=800,early_stopping=True,random_state=0).fit(X,Y)
def a2(cw, runs, more=(), letter='a2'):
    """Net A2: a list of the runs held back with (error, late by in rows), and the net. more: the runs in which a net steered, for net A3."""
    said={r['file']:r for r in runs}; mark=lambda f,k: bool(said[os.path.basename(f)].get(k))
    test=[f for f in cw if mark(f,'shadow') and not mark(f,'recoveries')]; train=[f for f in cw if f not in test]
    q=[feats(f,False,WINDOW2,AHEAD2) for f in train]; X=np.concatenate([v[0] for v in q]); Y=np.concatenate([v[1] for v in q])
    own=[his(f) for f in more]; X=np.concatenate([X,*(v[0] for v in own)]); Y=np.concatenate([Y,*(v[1] for v in own)]); net=fit(X,Y)
    print('sonar only, not late (%s) train rows'%letter.upper(),len(X),'from',len(train),'runs'+(' and, his driving where a net steered:' if own else ''),*(len(v[0]) for v in own)); each=[]
    for f in test:
        Xt,Yt,_=feats(f,False,WINDOW2); p=net.predict(Xt); each.append((np.abs(p-Yt).mean(0),late(p[:,0],Yt[:,0])))
        hard=np.abs(Yt[:,0])>HARD; part=(p[hard,0]*np.sign(Yt[hard,0])).mean()/np.abs(Yt[hard,0]).mean()
        print('  %s steering error %.3f, late by %.1f s; in his hard turns (over %.1f) it steers %.0f %% of what he does'%(os.path.basename(f)[6:25],each[-1][0][0],each[-1][1]/10,HARD,100*part))
    r=dict(net=net,n_train=len(X),mae=np.mean([e[0] for e in each],0),each=each); export(letter,r,False,[*train,*more],test,WINDOW2,AHEAD2)
    return r
def main():
    files=sorted(glob.glob(D+'skid4*.jsonl')); runs=[json.loads(l) for l in open(D+'runs.jsonl')]
    way={r['file']:r['direction'] for r in runs if not r.get('shadow')}
    cw=[f for f in files if way.get(os.path.basename(f))=='cw']; TEST=[f for f in cw if TEST_RUN in f][0]; TRAIN=[f for f in cw if f!=TEST]
    res={}
    for letter,name,gyro in (('a','sonar only',False),('b','sonar + turn rate',True)):
        Xtr=np.concatenate([feats(f,gyro)[0] for f in TRAIN]); Ytr=np.concatenate([feats(f,gyro)[1] for f in TRAIN])
        Xte,Yte,mte=feats(TEST,gyro)
        net=fit(Xtr,Ytr)
        P=net.predict(Xte); base=np.tile(Ytr.mean(0),(len(Yte),1))
        res[name]=dict(net=net,P=P,Yte=Yte,mte=mte,n_train=len(Xtr),n_in=Xtr.shape[1],
            mae=np.abs(P-Yte).mean(0),mae_base=np.abs(base-Yte).mean(0),r2=[r2_score(Yte[:,k],P[:,k]) for k in (0,1)],
            params=sum(w.size for w in net.coefs_)+sum(b.size for b in net.intercepts_))
        print(name,'train rows',len(Xtr),'test rows',len(Xte),'inputs',Xtr.shape[1],'params',res[name]['params'])
        print('  steering MAE %.3f (always-average %.3f) R2 %.2f | throttle MAE %.3f (avg %.3f) R2 %.2f'%(res[name]['mae'][0],res[name]['mae_base'][0],res[name]['r2'][0],res[name]['mae'][1],res[name]['mae_base'][1],res[name]['r2'][1]))
        export(letter,res[name],gyro,TRAIN,TEST)
    res['a2']=a2([f for f in files if {r['file']:r['direction'] for r in runs}.get(os.path.basename(f))=='cw'],runs)
    if len(sys.argv)>2: res['a3']=a2([f for f in files if {r['file']:r['direction'] for r in runs}.get(os.path.basename(f))=='cw'],runs,sorted(glob.glob(sys.argv[2].rstrip('/\\')+'/skid4*.jsonl')),'a3')
    import pickle; pickle.dump(res,open('res.pkl','wb'))
    Ytr=np.concatenate([feats(f)[1] for f in TRAIN]); print('steer mean/std',Ytr[:,0].mean(),Ytr[:,0].std(),'thr mean/std',Ytr[:,1].mean(),Ytr[:,1].std())
if __name__=='__main__': main()
