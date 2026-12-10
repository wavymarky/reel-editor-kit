"""Re-time a cut's captions from its own audio. Usage: python3 scripts/align_captions.py <take>
Needs work/<take>/caption_lines.json: the exact words per cut segment, in edl order ("" for silent segments,
{"pieces": [...]} for a "voice" segment with several pieces). Run after every `reel.py cut` (cut rewrites
cut_words.json), then `reel.py build`. Each word stays inside its own segment, laid out by syllables along
the voiced audio, so captions read exactly as written and never land in a pause or the wrong line."""
import sys,re,json,subprocess,wave,struct,math
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
take=sys.argv[1]; wd=ROOT/'work'/take
lines=json.load(open(wd/'caption_lines.json'))
wav=wd/'_cut16.wav'
subprocess.run(['ffmpeg','-v','error','-y','-i',str(wd/'cut.mp4'),'-vn','-ac','1','-ar','16000',str(wav)],check=True)
w=wave.open(str(wav)); sr=w.getframerate(); x=struct.unpack(f'<{w.getnframes()}h',w.readframes(w.getnframes()))
H=int(sr*0.02); db=[]
for i in range(0,len(x)-H,H):
    r=math.sqrt(sum(v*v for v in x[i:i+H])/H)/32768; db.append(20*math.log10(r+1e-9))
dur=len(x)/sr
def voiced(a,b,thr):
    return [a+(k-int(a/0.02))*0.02 for k in range(int(a/0.02),min(len(db),int(b/0.02))) if db[k]>thr]
syl=lambda t:max(1,len(re.findall(r'[aeiouy]+',t.lower().replace("e'","'"))))
cm=json.load(open(wd/'cut_map.json')); edges=[c['cut_at'] for c in cm]+[dur]
spans=[]
for c,a,b,ln in zip(cm,edges,edges[1:],lines):
    if isinstance(ln,dict):
        sp=(b-a)/sum(v['out']-v['in'] for v in c['voice']); t=a
        for v,txt in zip(c['voice'],ln['pieces']):
            d=(v['out']-v['in'])*sp; spans.append((txt,t,t+d)); t+=d
    elif ln: spans.append((ln,a,b))
out=[]
for txt,a,b in spans:
    seg=[d for k,d in enumerate(db[int(a/0.02):int(b/0.02)])]
    peak=max(seg) if seg else -60
    thr=max(peak-22,-42)
    fr=voiced(a,b,thr)  # voiced 20ms frames
    if not fr: fr=[a]
    toks=txt.split(); wts=[syl(t)+0.4 for t in toks]; tot=sum(wts)
    # collapse silences >0.12s that sit between words: the voiced axis
    cum=0; marks=[]
    for t_ in toks: marks.append(cum/tot); cum+=wts[toks.index(t_)] if False else 0
    acc=0
    for k,t_ in enumerate(toks):
        f0=acc/tot; acc+=wts[k]; f1=acc/tot
        i0=min(len(fr)-1,int(f0*len(fr))); i1=min(len(fr)-1,max(i0,int(f1*len(fr))-1))
        out.append({'text':t_,'start':round(fr[i0],3),'end':round(fr[i1]+0.02,3)})
wav.unlink()
for i,o in enumerate(out):
    o['i']=i
    if i+1<len(out): o['end']=min(o['end'],out[i+1]['start'])
json.dump([{'i':o['i'],'text':o['text'],'start':o['start'],'end':o['end']} for o in out],open(wd/'cut_words.json','w'),indent=1)
print(' '.join(f"{o['text']}@{o['start']:.2f}" for o in out))
