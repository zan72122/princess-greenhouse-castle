#!/usr/bin/env python3
"""Supplement to eye.py (never replaces it), same 1440 px canonical width.
band   : energy of horizontal streaks after removing real structure (row-mean residual of flat columns)
blown  : share of near-white pixels that also lost their hue (V>=245 and S<=45)
hue_sd : circular spread of hue among bright flower/window pixels, chroma mean
usage  : eye_extra.py <dir> <out.json>"""
import cv2, numpy as np, sys, json, glob, os
def one(f):
    im=cv2.imread(f); h,w=im.shape[:2]; im=cv2.resize(im,(1440,int(h*1440/w)),interpolation=cv2.INTER_AREA); g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32); hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV); lab=cv2.cvtColor(im.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
    # horizontal streaks: smooth strongly along x, high-pass along y, look only where vertical structure is weak
    sx=cv2.blur(g,(121,1)); hp=sx-cv2.GaussianBlur(sx,(1,41),0,sigmaX=.1,sigmaY=9); e=cv2.blur(np.abs(cv2.Sobel(g,cv2.CV_32F,1,0)),(121,9)); flat=e<np.percentile(e,35); band=float(np.sqrt((hp[flat]**2).mean()))
    V=hsv[...,2]; S=hsv[...,1]; blown=float(((V>=245)&(S<=45)).mean()); dark=float((g<=12).mean()); C=np.hypot(lab[...,1],lab[...,2]); L=lab[...,0]; achr=float(((C<4)&(L>15)&(L<92)).mean())
    return dict(band=round(band,3),blown_white_ratio=round(blown,5),dark_ratio_le12=round(dark,4),achromatic_ratio=round(achr,4),L_p1_p50_p99=[round(float(x),1) for x in np.percentile(L,[1,50,99])],chroma_mean=round(float(C.mean()),2))
if __name__=='__main__':
    r={os.path.basename(f)[:-4]:one(f) for f in sorted(glob.glob(sys.argv[1]+'/*.png')) if '_depth' not in f}; json.dump(r,open(sys.argv[2],'w'),indent=1); [print(k,v) for k,v in r.items()]
