import re
k=lambda l:re.sub(r'^\d+ mi ','',re.sub(r' \(.*','',l)).strip()
a=[l for l in open('D:/timetables/work/un_s.txt',encoding='utf-8')][1:]; b={k(l) for l in open('D:/timetables/work/un_r.txt',encoding='utf-8')}
t=[l for l in a if k(l) not in b]; print(len(a),'gone at the end;',len(t),'of them were there after the join'); print(''.join(x[:170]+'\n' for x in [l.rstrip() for l in t if int(l.split()[0])>40][:40]))
