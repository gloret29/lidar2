import pcbnew,sys
L='/usr/share/kicad/footprints/'
for f in sys.argv[1:]:
    lib,n=f.split(':'); fp=pcbnew.FootprintLoad(L+lib+'.pretty',n)
    def box(pts): 
        xs=[p[0] for p in pts];ys=[p[1] for p in pts]; return 'x %.1f..%.1f y %.1f..%.1f'%(min(xs),max(xs),min(ys),max(ys))
    T=pcbnew.ToMM
    pads=[]
    for p in fp.Pads():
        b=p.GetBoundingBox(); pads+=[(T(b.GetLeft()),T(b.GetTop())),(T(b.GetRight()),T(b.GetBottom()))]
    c=fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    print('%-48s pads %s | cour x %.1f..%.1f y %.1f..%.1f'%(n[:48],box(pads),T(c.GetLeft()),T(c.GetRight()),T(c.GetTop()),T(c.GetBottom())))
