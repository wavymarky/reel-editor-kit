# Apple Log (Apple Log Profile white paper constants) -> Rec.709 display, as a 33^3 .cube
import math, sys
R0=-0.05641088; Rt=0.01; c=47.28711236; b=0.00964052; g=0.08550479; B=0.69336945
Pt=c*(Rt-R0)**2
def decode(p):
    if p>=Pt: return 2**((p-B)/g)-b
    if p>=0: return math.sqrt(p/c)+R0
    return R0
M=[[1.6605,-0.5876,-0.0728],[-0.1246,1.1329,-0.0083],[-0.0182,-0.1006,1.1187]]  # 2020->709
exp=float(sys.argv[1]) if len(sys.argv)>1 else 1.0
def tone(x):
    x=max(0.0,x*exp)
    # Hable filmic, white point 4
    A,Bb,C,D,E,F=0.22,0.30,0.10,0.20,0.01,0.30
    h=lambda v:((v*(A*v+C*Bb)+D*E)/(v*(A*v+Bb)+D*F))-E/F
    return h(x*2.0)/h(4.0)
def oetf(l):
    l=min(max(l,0.0),1.0)
    return 4.5*l if l<0.018 else 1.099*l**0.45-0.099
N=33
out=[f"TITLE \"AppleLog to 709\"",f"LUT_3D_SIZE {N}"]
for bi in range(N):
  for gi in range(N):
    for ri in range(N):
      rgb=[decode(ri/(N-1)),decode(gi/(N-1)),decode(bi/(N-1))]
      lin=[sum(M[i][j]*rgb[j] for j in range(3)) for i in range(3)]
      out.append(" ".join(f"{oetf(tone(v)):.6f}" for v in lin))
open(sys.argv[2] if len(sys.argv)>2 else "applelog709.cube","w").write("\n".join(out)+"\n")
