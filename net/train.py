"""The two small nets (chat, 31 Dec 2026):  python net/train.py <folder with the runs and runs.jsonl>      needs numpy and scikit-learn
Prints how well they do on the run held back, and writes them to net/models/a.json and b.json (Task 25): the Pi reads those (hovernode_fleet/shadow.py)
and needs neither. inputs() below is the reference for how the inputs are made. Runs marked "shadow" in the list are left out."""
import numpy as np, glob, os, json, sys
from prep import load, D
from sklearn.neural_network import MLPRegressor
from sklearn.metrics import r2_score
LAGS=[0,3,6,10]            # rows back (10 rows a second)
SENSORS=(0,1,2); WINDOW=5; FAR=2000.; RATE=60.; TEST_RUN='11-02-22'; HERE=os.path.dirname(os.path.abspath(__file__))
def causal_med(a,k=WINDOW):
    a=a.astype(float).copy(); a[a<=0]=np.nan; out=np.empty(len(a))
    for i in range(len(a)):
        w=a[max(0,i-k+1):i+1]; w=w[~np.isnan(w)]
        out[i]=np.median(w) if len(w) else FAR
    return np.clip(out,0,FAR)/FAR
def inputs(s, y, gyro=False):
    """The inputs of every row of a run. The first max(LAGS) rows are not good: np.roll brings the run's end round into them."""
    F=np.stack([causal_med(s[:,j]) for j in SENSORS],1)
    cols=[np.roll(F,l,axis=0) for l in LAGS]
    if gyro:
        r=y[:,1].copy()
        idx=np.arange(len(r)); ok=~np.isnan(r); r=np.interp(idx,idx[ok],r[ok])     # across rows without a heading; the Pi cannot see ahead and holds the last one
        cols.append((r/RATE)[:,None])
    return np.concatenate(cols,1)
def feats(f, gyro=False):
    m,p,s,c,y=load(f); h=y[:,0]
    i0=int(np.nanargmax(h)); i1=int(np.nanargmin(h))
    if i1<i0: i0,i1=i1,i0                     # counter-clockwise runs
    X=inputs(s,y,gyro); Y=np.stack([(c[:,0]-1500)/500.,(c[:,1]-1500)/500.],1)
    sl=slice(max(i0,max(LAGS)),i1)
    return X[sl],Y[sl],m[sl]
def export(letter, r, gyro, trained, test):
    """One net as the Pi reads it. json writes each number so that reading it gives the same number again."""
    net=r['net']; assert net.activation=='tanh' and net.out_activation_=='identity'
    words=['the front left, front centre and front right distance sensors, in this order',
           'each one: the middle of the valid readings among the last %d rows, this row included (0 and -1 are not valid); none valid: %g mm; at most %g mm; divided by %g'%(WINDOW,FAR,FAR,FAR),
           'those three from this row and from %d, %d and %d rows ago (10 rows a second): numbers 1 to %d'%(*LAGS[1:],len(LAGS)*len(SENSORS))]
    if gyro: words.append('number 13: the turn rate of this row in degrees a second, + to the left, divided by %g; where the heading is unknown the last known rate'%RATE)
    d=dict(net=letter,name='three front sonars and their last second'+(' and the turn rate' if gyro else ''),trained_on=[os.path.basename(f) for f in trained],rows=r['n_train'],held_back=os.path.basename(test),
        steering_error=round(float(r['mae'][0]),4),throttle_error=round(float(r['mae'][1]),4),inputs_in_words=words,
        inputs=dict(sensors=list(SENSORS),window_rows=WINDOW,far_mm=FAR,lags_rows=LAGS,rows_a_second=10,rate_divided_by=RATE if gyro else None),
        outputs='steering, then throttle: (stick in us - 1500) / 500, so -1 to 1; steering + is to the right',activation='tanh, the last layer plain',
        layers=[dict(weights=w.T.tolist(),bias=b.tolist()) for w,b in zip(net.coefs_,net.intercepts_)],layers_in_words='weights: one line for each cell of the layer, one number in it for each input')
    os.makedirs(os.path.join(HERE,'models'),exist_ok=True)
    with open(os.path.join(HERE,'models',letter+'.json'),'w',encoding='utf-8',newline='\n') as o: json.dump(d,o,indent=1); o.write('\n')
def main():
    files=sorted(glob.glob(D+'skid4*.jsonl')); runs=[json.loads(l) for l in open(D+'runs.jsonl')]
    way={r['file']:r['direction'] for r in runs if not r.get('shadow')}
    cw=[f for f in files if way.get(os.path.basename(f))=='cw']; TEST=[f for f in cw if TEST_RUN in f][0]; TRAIN=[f for f in cw if f!=TEST]
    res={}
    for letter,name,gyro in (('a','sonar only',False),('b','sonar + turn rate',True)):
        Xtr=np.concatenate([feats(f,gyro)[0] for f in TRAIN]); Ytr=np.concatenate([feats(f,gyro)[1] for f in TRAIN])
        Xte,Yte,mte=feats(TEST,gyro)
        net=MLPRegressor(hidden_layer_sizes=(24,24),activation='tanh',alpha=1e-3,max_iter=800,early_stopping=True,random_state=0).fit(Xtr,Ytr)
        P=net.predict(Xte); base=np.tile(Ytr.mean(0),(len(Yte),1))
        res[name]=dict(net=net,P=P,Yte=Yte,mte=mte,n_train=len(Xtr),n_in=Xtr.shape[1],
            mae=np.abs(P-Yte).mean(0),mae_base=np.abs(base-Yte).mean(0),r2=[r2_score(Yte[:,k],P[:,k]) for k in (0,1)],
            params=sum(w.size for w in net.coefs_)+sum(b.size for b in net.intercepts_))
        print(name,'train rows',len(Xtr),'test rows',len(Xte),'inputs',Xtr.shape[1],'params',res[name]['params'])
        print('  steering MAE %.3f (always-average %.3f) R2 %.2f | throttle MAE %.3f (avg %.3f) R2 %.2f'%(res[name]['mae'][0],res[name]['mae_base'][0],res[name]['r2'][0],res[name]['mae'][1],res[name]['mae_base'][1],res[name]['r2'][1]))
        export(letter,res[name],gyro,TRAIN,TEST)
    import pickle; pickle.dump(res,open('res.pkl','wb'))
    Ytr=np.concatenate([feats(f)[1] for f in TRAIN]); print('steer mean/std',Ytr[:,0].mean(),Ytr[:,0].std(),'thr mean/std',Ytr[:,1].mean(),Ytr[:,1].std())
if __name__=='__main__': main()
