from pathlib import Path
import numpy as np,subprocess,tempfile
D=Path(__file__).resolve().parents[1]
sdk=D.parents[1]
subprocess.run([str(sdk/'.sdk-tools/zigenv/Scripts/python.exe'),'-m','ziglang','c++','-std=c++17','-O2','-I'+str(sdk/'tools/host-sim'),'-I'+str(sdk/'framework'),str(D/'tests/adapter.cpp'),'-o',str(D/'build/control_test.exe')],check=True)
with tempfile.TemporaryDirectory() as tmp:
 a=Path(tmp)/'in';b=Path(tmp)/'out'
 for r in [44100,48000,96000]:
  def run(n,x,params):
   f=next((D/'build/native').glob('*.dll'))
   cmd=[str(D/'build/control_test.exe'),str(f),str(r),'113','-1',str(len(x)),str(a),str(b)]
   for k,v in params.items():cmd.extend((str(k),str(v)))
   x.astype('f').tofile(a)
   subprocess.run(cmd,check=True,capture_output=True)
   y=np.fromfile(b,'f').reshape(-1,2)
   assert np.isfinite(y).all() and np.max(abs(y))<=1
   return y

  x=np.sin(np.arange(r)[:,None]*np.array([440,660])*2*np.pi/r)*.15
  count=24 if D.name=='Alloyz' else 41
  assert np.max(abs(run('',x,{3:0})-x))<1e-6
  stock=run('',x,{})
  assert np.array_equal(stock,run('',x,dict.fromkeys(range(count-8,count-1),.81)))
  for v in [0,1]:run('',x,{**dict.fromkeys(range(count),v),3:1,count-1:1})
  burst=np.zeros((r*5,2))
  burst[:r//2]=x[:r//2]
  tail=run('',burst,({1:1,14:1,21:1,23:1} if count==24 else {1:1,13:0,30:1,38:1,40:1}))
  assert np.max(abs(tail[-r//4:]))<1e-4
  if count==24:
   for direction,dbl,freq in [(0,0,303),(1,0,577),(1,1,714),(0,.5,166)]:
    y=run('',x,{1:1,2:direction,7:dbl})
    spec=abs(np.fft.rfft(y[:,0]*np.hanning(r)))
    assert abs(np.argmax(spec)-freq)<=1
    print(r,'main Hz',np.argmax(spec))
   z=run('',x,{1:1,5:1,4:np.log(220)/np.log(4000)})
   assert np.max(abs(z-stock))>.05
  else:
   a.write_bytes(bytes(8))
   subprocess.run([str(D/'build/control_test.exe'),str(D/'build/native/braidz.dll'),str(r),'113','-1','1',str(a),str(b)],check=True)
   print(r,'all 512 Blender, lock, recall and Undo cases passed')
   tones=[run('',x,{1:1,k:v/3}) for k in (6,10,14) for v in range(4)]
   for k in range(0,12,4):
    for j in range(k,k+4):
     for i in range(k,j):assert np.max(abs(tones[i]-tones[j]))>.0001
