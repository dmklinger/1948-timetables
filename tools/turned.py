"""Tables printed sideways on an upright page. run_all.py turns only landscape pages, so these were never read. Each one is cut out, turned upright and saved as a page of its own, work/pages/<page>_s.jpeg
(_s2, _s3 … for a second cut from the same page); every later step then treats it like any other page. Usage: python turned.py [name …]"""
import sys,cv2,numpy as np,pathlib
import read_page as RP
R=pathlib.Path(__file__).resolve().parent.parent; PG=R/'work/pages'
# name: left, top, right, bottom as shares of the page (+ 'dn' when the print runs downwards; it nearly always runs upwards)
CUT={
'bus_0051_s':(.04,.57,.84,.808),'bus_0071_s':(.02,.062,.48,.612),'bus_0116_s':(.52,.255,.965,.812),'bus_0385_s':(.025,.6,.54,.817),'bus_0385_s2':(.545,.08,.965,.817),'bus_0462_s':(.33,.402,.505,.597),
'bus_0478_s':(.53,.045,.965,.762),'bus_0586_s':(.505,.045,.975,.56),'bus_0719_s':(.03,.44,.25,.815),'bus_0279_s':(.7,.068,.972,.812),'bus_0524_s':(.675,.055,.982,.822),'bus_0181_s':(.04,.08,.315,.822),
'bus_0231_s':(.03,.055,.975,.377),'bus_0231_s2':(.73,.39,.965,.812),'bus_0566_s':(.675,.075,.975,.812),'bus_0285_s':(.775,.085,.975,.795),'bus_0186_s':(.715,.295,.98,.815),'bus_0890_s':(.033,.4,.965,.815),
'bus_0215_s':(.033,.077,.965,.388),'bus_0233_s':(.04,.105,.452,.795),'bus_0141_s':(.03,.375,.975,.822),'bus_0718_s':(.63,.083,.958,.565),'bus_0718_s2':(.69,.583,.958,.82),'bus_0185_s':(.678,.41,.963,.775),
'bus_0151_s':(.038,.462,.43,.787),'bus_0722_s':(.785,.085,.978,.615),'bus_0099_s':(.043,.043,.272,.818),'bus_0540_s':(.708,.078,.982,.765),'bus_0191_s':(.76,.315,.963,.812),'bus_0242_s':(.028,.18,.26,.545),
'bus_0433_s':(.03,.038,.333,.808),'bus_0522_s':(.625,.09,.805,.385),'bus_0702_s':(.733,.095,.958,.605),'bus_0226_s':(.503,.395,.958,.812),'bus_0709_s':(.033,.155,.193,.565),'bus_0258_s':(.033,.55,.635,.795),'bus_0064_s':(.033,.562,.612,.815),'bus_0723_s':(.033,.388,.965,.815),'bus_0723_s2':(.033,.055,.965,.392),'bus_0038_s':(.033,.427,.72,.815),'bus_0038_s2':(.033,.048,.72,.432),'bus_0053_s':(.035,.635,.43,.812),'bus_0134_s':(.04,.565,.445,.812),
'bus_0858_s':(.765,.54,.962,.805),'bus_0364_s':(.045,.462,.37,.65),
}
# tables whose column lines are too faint to be found one by one: name: (top, bottom, left line, right line) of each run of time columns, in pixels of the cut
HALVES={'bus_0279_s','bus_0433_s','bus_0524_s','bus_0890_s'}      # a faint line between two columns, which read_page.halves finds
GRID={'bus_0478_s':[(59,241,54,620)],'bus_0181_s':[(66,227,189,1522),(244,395,189,1522)],'bus_0186_s':[(86,197,337,916,30),(238,347,337,1051,30)],'bus_0231_s':[(82,737,37,268,28),(82,737,431,663,28)],'bus_0231_s2':[(96,264,82,385,30),(96,264,594,866,30)]}
def grid(name,rs,g):
    """the best whole set of lines for such a run: as dark and gapless as possible, 22-44 px apart (or from the width given)"""
    for a,z,l,r,*w in GRID.get(name,()):
        k=(RP.ridge(g,7)>0)[a:z]; X=range(int(l),int(r)+1); q={x:float(np.mean([t.mean() for t in np.array_split(k[:,x-1:x+2].any(1),4)])*.5+.5*min(t.mean() for t in np.array_split(k[:,x-1:x+2].any(1),4)))-.42 for x in X}
        B={X[0]:(0,None)}
        for x in X[1:]:
            c=[(B[p][0]+q[x],p) for p in range(x-44,x-(w or [22])[0]+1) if p in B]
            if c: B[x]=max(c)
        e=max((x for x in B if x>=X[-1]-4),key=lambda x:B[x][0],default=None); L=[]
        while e is not None: L.append(e); e=B[e][1]
        rs=[[u[0],p,v] for u in rs for p,v in (((u[1],min(u[2],a)),(max(u[1],z),u[2])) if l-12<u[0]<r+12 else ((u[1],u[2]),)) if v-p>=40]+[[float(x),a,z] for x in L]
    return sorted(rs)
def lean(g,k): h,w=g.shape[:2]; return cv2.warpAffine(g,np.float32([[1,k,-k*h/2],[0,1,0]]),(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def upright(g):
    """the lean of the column lines, which the page's own straightening (by its level lines) leaves in: the slant at which most of the thin lines stand straight up"""
    r=(RP.ridge(g,14)>0).astype(np.float32); r=cv2.morphologyEx(r,cv2.MORPH_OPEN,np.ones((15,1),np.uint8)); s=lambda k:float((lean(r,k).sum(0)**2).sum())      # thin lines pile up in few columns when they stand straight
    K=np.arange(-.04,.0401,.002); k=float(K[int(np.argmax([s(k) for k in K]))]); K=k+np.arange(-.0015,.0016,.0005); w=[s(k) for k in K]; return float(K[int(np.argmax(w))]) if max(w)>1.03*s(0) else 0.
def cut(n):
    x0,y0,x1,y1,*d=CUT[n]; g=cv2.imread(str(PG/(n[:n.index('_s')]+'.jpeg')),0); h,w=g.shape; g=g[int(y0*h):int(y1*h),int(x0*w):int(x1*w)]
    g=cv2.rotate(g,cv2.ROTATE_90_COUNTERCLOCKWISE if d else cv2.ROTATE_90_CLOCKWISE); g,_=RP.deskew(g); k=upright(g); g=lean(g,k); g=cv2.copyMakeBorder(g,30,30,30,30,cv2.BORDER_CONSTANT,value=int(np.median(g))); cv2.imwrite(str(PG/(n+'.jpeg')),g,[cv2.IMWRITE_JPEG_QUALITY,95]); return n,round(k,3),g.shape
def flat(n):
    """a whole upright page whose column lines lean: the page set straight, saved as <page>_u and read instead of the first one (REREAD)"""
    g=cv2.imread(str(PG/(n+'.jpeg')),0); g,_=RP.deskew(g); k=upright(g); g=lean(g,k); cv2.imwrite(str(PG/(n+'_u.jpeg')),g,[cv2.IMWRITE_JPEG_QUALITY,95]); return n+'_u',round(k,3),g.shape
if __name__=='__main__':
    if '-flat' in sys.argv: [print(*flat(n)) for n in sys.argv[2:]]; sys.exit()
    for n in sys.argv[1:] or CUT: print(*cut(n))
