import json, numpy as np, glob, os
import sys
D=(sys.argv[1] if len(sys.argv)>1 else '.').rstrip('/\\')+'/'   # folder with the runs and runs.jsonl
def load(f):
    rows=[json.loads(l) for l in open(f)]; rows=[r for r in rows if r.get('k')=='row']
    m=np.array([r['m'] for r in rows]); m-=m[0]
    p=np.array([r['p'] for r in rows],float); s=np.array([r['s'] for r in rows],float); c=np.array([r['c'] for r in rows],float)
    y=np.array([[np.nan if (r.get('y') is None or r['y'][0] is None) else r['y'][0], np.nan if (r.get('y') is None or r['y'][1] is None) else r['y'][1], 0 if r.get('y') is None or r['y'][2] is None else r['y'][2]] for r in rows])
    return m,p,s,c,y
if __name__=='__main__':
    for f in sorted(glob.glob(D+'skid4*.jsonl')):
        m,p,s,c,y=load(f); h=y[:,0]; ok=~np.isnan(h)
        print(os.path.basename(f)[6:25], len(m), 'hmin %.0f hmax %.0f hend %.0f'%(np.nanmin(h),np.nanmax(h),h[ok][-1]), 'ch1 %d..%d ch2 %d..%d'%(c[:,0].min(),c[:,0].max(),c[:,1].min(),c[:,1].max()), 'ch5',np.unique(c[:,4])[:4])
