import numpy as np,soundfile as sf, csv,sys,json,subprocess,re
from pathlib import Path
from scipy.signal import oaconvolve,resample_poly
from scipy.ndimage import maximum_filter1d,uniform_filter1d
from importlib.util import spec_from_file_location,module_from_spec
HERE=Path(__file__).resolve().parent
for ident,name in [('03','pam'),('02','variations')]:
 base=next(HERE.parent.glob(ident+'_*')); path=base/'audio'/('帕姆.wav' if ident=='03' else '八日变奏.wav')
 spec=spec_from_file_location('orchestra',base/'src/orchestra.py');mod=module_from_spec(spec);spec.loader.exec_module(mod)
 s=json.loads((base/'score/performance.json').read_text());S=44100;N=round(S*s['length'])
 dry=np.zeros((N,2),np.float32);wet=np.zeros(N,np.float32);piano=np.zeros((N,2),np.float32);pw=np.zeros(N,np.float32)
 for note in s['notes']:
  y=mod.sound(note);i=note['i'];pan=mod.PAN[i];theta=(pan+1)*np.pi/4
  j=int(round(note['start']*S));wet[j:j+len(y)]+=y
  for c,coef in enumerate([np.cos(theta),np.sin(theta)]):
   dry[j:j+len(y),c]+=y*coef
   if i==13:piano[j:j+len(y),c]+=y*coef
  if i==13:pw[j:j+len(y)]+=y
 print('computed',name,'direct signal',flush=True)
 for c in range(2):
  dry[:,c]+=oaconvolve(wet,mod.ir(c))[:N]*.76;piano[:,c]+=oaconvolve(pw,mod.ir(c))[:N]*.76
  dry[-S:,c]*=np.linspace(1,0,S)
 peak=np.max(abs(dry),axis=1)
 guide=maximum_filter1d(peak,size=round(.25*S));gain=np.minimum(1,(np.quantile(peak,.992)/np.maximum(guide,1.e-6))**.58)
 gain=uniform_filter1d(gain,size=round(S*.19))
 actual=sf.read(path,dtype='float32')[0]
 fac=np.abs(actual).max()/np.max(peak*gain)
 error=np.max(np.abs(dry*fac*gain[:,None]-actual))
 vol=20*np.log10(np.maximum(gain,1e-6))
 print(name,'match error',error,'max gain cut',vol.min(),'gain_percentile',np.percentile(vol,[1,10,50,90]),'gain active',np.mean(vol<-.01),flush=True)
 def measure(a):
  out=subprocess.run(['ffmpeg','-hide_banner','-f','f32le','-ar','44100','-ac','2','-i','-','-af','ebur128=peak=true','-f','null','-'],input=np.ascontiguousarray(a,dtype='<f4').tobytes(),capture_output=True,check=True).stderr
  summ=out.decode().split('Summary:')[-1]
  return tuple(float(re.search(x,summ)[1])for x in [r'I:\s+([-\d.]+) LUFS',r'Peak:\s+([-\d.]+) dBFS',r'LRA:\s+([-\d.]+) LU'])
 with (HERE/('帕姆' if ident=='03' else '八日变奏')/'响度测量.csv').open(encoding='utf-8-sig') as file:rows=list(csv.DictReader(file))
 result=[]
 for row in rows:
  i,j=int(row['from_s']),int(row['to_s']);t=slice(i*S,j*S)
  pre,tp,lra=measure(dry[t]*fac);npiano=measure((dry[t]-piano[t])*fac)[0]
  avg=round(float(row['old_LUFS'])-pre,1)
  result.append([i,j,pre,tp,lra,row['old_LUFS'],row['old_LRA_whole'],avg,round(float(vol[t].min()),1),npiano])
  print(name,'pre',*result[-1],flush=True)
 with open(HERE/('帕姆' if ident=='03' else '八日变奏')/'原版压峰复算.csv','w') as f:
  w=csv.writer(f);w.writerow('from_s to_s preLUFS preTP preLRA postLUFS postLRA gain_lu strongest_cut_dB no_piano_LUFS'.split());w.writerows(result)
 mod.raw.cache_clear();mod.instrument.cache_clear()
 del dry,wet,piano,pw,actual,peak,guide,gain
