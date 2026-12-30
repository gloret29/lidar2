"""Lit les broches d'un symbole dans les bibliothèques KiCad (héritage compris)."""
import re,sys
def parse(s):
    tok=re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',s)
    st=[[]]
    for t in tok:
        if t=='(': st.append([])
        elif t==')': x=st.pop(); st[-1].append(x)
        else: st[-1].append(t.strip('"'))
    return st[0][0]
_c={}
def pins(lib,name):
    if lib not in _c:
        _c[lib]={x[1]:x for x in parse(open('/usr/share/kicad/symbols/%s.kicad_sym'%lib).read()) if isinstance(x,list) and x[0]=='symbol'}
    s=_c[lib][name]; out={}
    for x in s:
        if isinstance(x,list) and x[0]=='extends': return pins(lib,x[1])
    def walk(n):
        for x in n:
            if isinstance(x,list):
                if x[0]=='pin':
                    d={y[0]:y[1] for y in x if isinstance(y,list)}
                    out[d['number']]=d['name']
                else: walk(x)
    walk(s); return out
def names(lib,motif):
    pins(lib,next(iter([x[1] for x in parse(open('/usr/share/kicad/symbols/%s.kicad_sym'%lib).read()) if isinstance(x,list) and x[0]=='symbol'])))
    return [n for n in _c[lib] if motif in n]
if __name__=='__main__':
    for a in sys.argv[1:]:
        lib,name=a.split(':')
        try:
            p=pins(lib,name); print(a,' '.join('%s=%s'%(k,v) for k,v in sorted(p.items(),key=lambda k:(len(k[0]),k[0]))))
        except KeyError: print(a,'introuvable ; proches:',names(lib,name[:5])[:12])
