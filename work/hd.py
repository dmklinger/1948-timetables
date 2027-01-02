# what names.py makes of headings: work/hd.py "heading" ...
import sys,re; sys.path.insert(0,'D:/timetables/tools'); src=open('D:/timetables/tools/names.py',encoding='utf8').read(); i=src.index("    for f in sorted((R/'transcripts/pages')"); j=src.index("    use=Counter(k for *_,k in raw)")
src=src[:i]+"    return heading\n"+src[j:].split("\ndef ",1)[0].split("\n")[0]+"\n"; g={'__file__':'D:/timetables/tools/names.py','__name__':'x'}; exec(compile(src.rsplit('\n    use=',1)[0],'n','exec'),g); h=g['collect']()
for s in sys.argv[1:]: print(s[:70],'->',h(s))
