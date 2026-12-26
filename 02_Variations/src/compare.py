"""Create a level-matched sample from two masters without changing their originals."""
from pathlib import Path
import sys, subprocess, re, json
from orchestra import ROOT,A,np,sf,S
y=[];report=[]
for path in [Path(sys.argv[1]),A/'八日变奏.wav']:
    proc=subprocess.run(['ffmpeg','-hide_banner','-t','16','-i',str(path),'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True,check=True)
    report.append([float(re.findall('I: +(-?[0-9.]+) LUFS',proc.stderr)[-1]),float(re.findall('Peak: +(-?[0-9.]+) dBFS',proc.stderr)[-1])])
    a,sr=sf.read(path,frames=16*S);assert sr==S
    a[-S//4:]*=np.linspace(1,0,S//4)[:,None];y.append(a)
target=min(-19,*[i-p-2.5 for i,p in report])
a,b=[x*10**((target-i)/20) for x,(i,p) in zip(y,report)]
sf.write(A/'同窗对比.wav',np.vstack((a,np.zeros((S,2)),b)),S,subtype='PCM_24')
print(report,target)
