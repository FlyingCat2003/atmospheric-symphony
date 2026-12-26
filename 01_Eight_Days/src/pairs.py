"""Two natural comparisons from the performance, at fixed velocity without ornaments."""
from render import voice,A,S,score,sf,np
a=np.zeros(16*S)
for i,idx in enumerate(['21-11-3','30-11-3','17-08-3','22-08-3']):
    n=next(x for x in score['notes'] if x['id']==idx and x['role']=='main')
    x=voice(dict(n,vel=76))
    st=int((.3+4*i)*S)
    a[st:st+len(x)]=x
    print(idx,n['note'],n['dur'])
sf.write(A/'降水对照.wav',.67*a/np.max(abs(a)),S,subtype='PCM_24')
