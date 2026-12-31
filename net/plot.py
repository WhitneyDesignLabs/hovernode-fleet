import pickle, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
res=pickle.load(open('res.pkl','rb')); a=res['sonar only']; b=res['sonar + turn rate']; t=a['mte']-a['mte'][0]
fig,ax=plt.subplots(3,1,figsize=(16,10),dpi=100,sharex=True)
ax[0].plot(t,a['Yte'][:,0],color='k',lw=1.6,label="Scott's steering stick"); ax[0].plot(t,a['P'][:,0],color='tab:red',lw=1.2,label='net, front sonars only (%d numbers in the net)'%a['params'])
ax[0].set_ylabel('steering\n(+1 = full one way)'); ax[0].legend(loc='upper right',fontsize=9); ax[0].set_title('Net A: three front sonars and their last second. Steering error %.2f of full stick; always holding the average stick would be %.2f.'%(a['mae'][0],a['mae_base'][0]),fontsize=11)
ax[1].plot(t,b['Yte'][:,0],color='k',lw=1.6,label="Scott's steering stick"); ax[1].plot(t,b['P'][:,0],color='tab:blue',lw=1.2,label='net, front sonars + turn rate')
ax[1].set_ylabel('steering'); ax[1].legend(loc='upper right',fontsize=9); ax[1].set_title('Net B: the same plus how fast the robot is turning right now. Steering error %.2f. Easier to score well, harder to trust (see text).'%b['mae'][0],fontsize=11)
ax[2].plot(t,a['Yte'][:,1],color='k',lw=1.6,label="Scott's throttle stick"); ax[2].plot(t,a['P'][:,1],color='tab:red',lw=1.2,label='net A'); ax[2].plot(t,b['P'][:,1],color='tab:blue',lw=1.0,label='net B')
ax[2].set_ylabel('throttle'); ax[2].set_xlabel('seconds into the four laps of the held-back run (31 Dec, 11:02, never shown to the net)'); ax[2].legend(loc='lower right',fontsize=9)
ax[2].set_title('Throttle: neither net predicts it much better than "hold the average".',fontsize=11)
for x in ax: x.grid(alpha=0.3)
fig.suptitle('skid4, first small net, desk test: what the net would have done with the sticks on a run it never saw. Trained on 10,329 rows (17 min) of clockwise laps.',fontsize=13)
fig.tight_layout(); fig.savefig('skid4-first-net-desk-test.png',facecolor='white')
