"""Eklemli 3B manken. Eksenler: yatay, yükseklik ve derinlik."""
from functools import lru_cache
from math import cos, sin, pi, radians, sqrt
from time import monotonic

import cv2
import numpy as np


def kure_olustur():
    rings, sectors = 8, 12
    points = []
    faces = []
    for i in range(rings + 1):
        lat = pi * (i / rings - .5)
        for j in range(sectors):
            lon = 2 * pi * j / sectors
            points.append((cos(lat)*cos(lon), sin(lat), cos(lat)*sin(lon)))
            if i < rings:
                a = i*sectors+j
                b = i*sectors+(j+1)%sectors
                faces.append((a, a+sectors, b+sectors, b))
    return np.array(points), np.array(faces)


SPHERE, FACES = kure_olustur()
SKIN, SHIRT, SHORTS = (153,186,219), (170,178,44), (102,88,73)
SHOE, WEIGHT = (194,211,220), (151,149,145)
FRAMES = 64


def mankeni_olustur(name, t):
    # Merkez çizgisinde kalça, omuz, diz, ayak bileği, dirsek ve el.
    if name == "sinav":
        angle = radians(12 + 9*(1-t))
        axis = np.array([-cos(angle), sin(angle)])
        ankle = np.array([.85,.12])
        knee, hip, shoulder = (ankle + axis*d for d in (.44,.88,1.46))
        wrist = np.array([-.56,.07])
        d = wrist-shoulder
        length = np.linalg.norm(d)
        elbow = (shoulder+wrist)/2 + np.array([-d[1],d[0]])/length*sqrt(max(0,.29**2-(length/2)**2))
        foot = ankle + [.10,-.08]
    elif name == "mekik":
        angle = radians(3 + 97*t)
        axis = np.array([-cos(angle),sin(angle)])
        hip = np.array([-.10,.14])
        shoulder = hip+.57*axis
        knee, ankle = np.array([.28,.45]), np.array([.58,.09])
        front = np.array([axis[1],-axis[0]])
        elbow = shoulder-.26*axis+.11*front
        wrist = shoulder-.09*axis+.16*front
        foot = ankle + [.15,-.04]
    else:
        ankle, knee, hip = np.array([0,.10]), np.array([.04,.54]), np.array([0,.98])
        axis = np.array([0,1])
        shoulder = hip+.56*axis
        elbow = shoulder+[.025,-.28]
        angle = radians(-84+135*t)
        wrist = elbow+.28*np.array([cos(angle),sin(angle)])
        foot = ankle+[.16,-.05]

    parts = []
    def eklem(point, z=0):
        return np.append(point,z)

    def parca_ekle(a,b,width,depth,color):
        parts.append((a,b,width,depth,color))

    parca_ekle(eklem(hip-.08*axis),eklem(shoulder+.055*axis),.139,.215,SHIRT)
    parca_ekle(eklem(hip-.11*axis),eklem(hip+.10*axis),.135,.177,SHORTS)
    parca_ekle(eklem(shoulder+.065*axis),eklem(shoulder+.30*axis),.094,.093,SKIN)
    for sign in (-1,1):
        h,k,a,f = [eklem(p,sign*.108) for p in (hip,knee,ankle,foot)]
        s,e,w = [eklem(p,sign*.20) for p in (shoulder,elbow,wrist)]
        parca_ekle(h,k,.086,.078,SHORTS)
        parca_ekle(k,a,.060,.055,SKIN)
        parca_ekle(a,f,.047,.058,SHOE)
        if name in ("lateral","press"):
            # Önden görünüm için her kol kendi tarafına açılır.
            s = np.array([sign*.20, shoulder[1], .0])
            if name == "lateral":
                arm = radians(8+82*t)
                fore = arm+.18
            else:
                arm = radians(82+77*t)
                fore = radians(174+2*t)
            e = s+.29*np.array([sign*sin(arm),-cos(arm),0])
            w = e+.27*np.array([sign*sin(fore),-cos(fore),0])
        parca_ekle(s,e,.060,.057,SHIRT)
        parca_ekle(e,w,.045,.045,SKIN)
        parca_ekle(w-[0,.035,0],w+[0,.035,0],.043,.041,SKIN)
        if name in ("curl","press","lateral"):
            parca_ekle(w-[0,0,.09],w+[0,0,.09],.020,.020,WEIGHT)
            for end in (-.09,.09):
                at = w+[0,0,end]
                parca_ekle(at-[0,0,.034],at+[0,0,.034],.068,.068,WEIGHT)
    if name in ("lateral","press"):
        # Gövde ve bacakları kollarla aynı ön görünüme döndür.
        for i,(a,b,width,depth,color) in enumerate(parts):
            if i<3 or (i-3)%9 < 3:
                parts[i]=(a[[2,1,0]],b[[2,1,0]],depth,width,color)
    return parts


@lru_cache(maxsize=192)
def kareyi_ciz(name, phase):
    panel = np.full((184,244,3),(45,35,27), np.uint8)
    t = (1-cos(2*pi*phase/FRAMES))/2
    scale = {"sinav":125,"mekik":146,"curl":78,"lateral":78,"press":68}[name]
    center = {"sinav":111,"mekik":123,"curl":116,"lateral":116,"press":116}[name]
    ground = 166
    cv2.line(panel,(10,ground),(234,ground),(80,70,60),1)
    polys, depths, colors = [], [], []
    for a,b,width,depth,color in mankeni_olustur(name,t):
        direction = (b-a)/np.linalg.norm(b-a)
        helper = [1,0,0] if abs(direction[2])>.9 else [0,0,1]
        across = np.cross(direction,helper)
        across /= np.linalg.norm(across)
        lateral = np.cross(across,direction)
        basis = np.array([across*width, (b-a)*.56, lateral*depth])
        vertices = SPHERE @ basis + (a+b)/2
        x,y,z = vertices.T
        u = .94*x+.342*z
        distance = -.342*x+.94*z
        screen = np.column_stack((center+scale*u, ground-scale*(.988*y-.155*distance)))
        normals = SPHERE @ np.linalg.inv(basis).T
        normals /= np.linalg.norm(normals,axis=1)[:,None]
        light = np.clip(normals @ [-.35,.72,.60],0,1)
        shades = .57+.43*light[FACES].mean(axis=1)
        polys.extend(np.rint(screen[FACES]).astype(np.int32))
        depths.extend((.988*distance+.155*y)[FACES].mean(axis=1))
        colors.extend((shades[:,None]*color).astype(int).tolist())
    for i in np.argsort(depths):
        cv2.fillConvexPoly(panel,polys[i],colors[i])
    label = {"sinav":"SINAV","mekik":"MEKIK","curl":"DAMBIL CURL","lateral":"LATERAL RAISE","press":"SHOULDER PRESS"}[name]
    cv2.putText(panel,"3D DEMO  /  "+label,(10,19),cv2.FONT_HERSHEY_SIMPLEX,.45,(232,232,225),1,cv2.LINE_AA)
    return panel


class HareketRehberi:
    def __init__(self, name):
        self.name = name
        self.start = monotonic()

    def ciz(self, frame):
        height,width = frame.shape[:2]
        scale = min(width*.35/244,height*.39/184,1.5)
        size = (max(1,round(244*scale)),max(1,round(184*scale)))
        # Hareketin hızı kameranın FPS değerine bağlı kalmasın diye süreyi kullanıyorum.
        phase = int((monotonic()-self.start)*FRAMES/3.8)%FRAMES
        tile = cv2.resize(kareyi_ciz(self.name,phase),size,interpolation=cv2.INTER_AREA)
        margin = min(8,width-size[0],height-size[1])
        bottom = height-margin
        frame[bottom-size[1]:bottom,margin:margin+size[0]] = tile
