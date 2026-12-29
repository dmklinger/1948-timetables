"""The two steps after read_page for new cuts (turned.py): boldness and level lines. Usage: python after_read.py name …"""
import sys,json,bold,hlines,read_page as R
if __name__=='__main__':
    p=R.R/'work/hlines.json'; H=json.load(open(p))
    for n in sys.argv[1:]:
        (bold.OUT/f'{n}.json').unlink(missing_ok=True); bold.job(n); k,v=hlines.job(n+'.jpeg'); H[k]=v; print(n,len(v))
    p.write_text(json.dumps(H))
