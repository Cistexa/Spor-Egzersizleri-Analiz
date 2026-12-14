"""Hareket döngüsünden poz aralıklarını öğrenen en yakın merkez modeli."""
import json
import math
from pathlib import Path

import numpy as np

FILE = Path(__file__).with_name("hareketler.json")
# Gövdenin dikeyle açısı, dirsek ve omuz açısı, bileğin omuza göre
# yüksekliği (gövde uzunluğu cinsinden). Her çift iki hareket ucudur.
POSES = {
    "sinav": [(72,84),(162,83),(72,40),(-.88,-.45)],
    "mekik": [(80,17),(68,68),(28,28),(-.18,-.20)],
    "curl": [(5,7),(161,47),(10,17),(-.98,-.15)],
    "lateral": [(4,6),(163,157),(12,88),(-.98,-.09)],
    "press": [(4,7),(85,167),(83,160),(.35,1.02)],
}
SCALE = np.repeat([24,38,32,.46],2)


def hareket_ozeti(rows):
    # Tek bir hatalı kare özeti bozmasın diye uç değerler yerine yüzdelikleri aldım.
    return np.percentile(rows,[10,90],axis=0).T.ravel()


def merkezleri_hesapla():
    rng = np.random.default_rng(51)
    centers = {}
    for name, ends in POSES.items():
        examples = []
        ends = np.array(ends)
        for _ in range(350):
            phase = np.linspace(0,2*np.pi,44) + rng.uniform(0,2*np.pi)
            blend = (1-np.cos(phase[:,None]))/2
            noise = rng.normal(size=(4,2))*np.array([7,15,13,.14])[:,None]
            a,b = (ends+noise).T
            examples.append(hareket_ozeti(a+blend*(b-a)))
        centers[name] = np.mean(examples,axis=0).tolist()
    FILE.write_text(json.dumps(centers,indent=2),encoding="utf8")


def hareket_tahmin_et(rows):
    if len(rows)<10:
        return None
    v = hareket_ozeti(rows)
    if max(v[1]-v[0], v[3]-v[2], v[5]-v[4]) < 22:
        return None
    centers = json.loads(FILE.read_text())
    uzakliklar = sorted((np.sqrt(np.mean(((v-c)/SCALE)**2)),name) for name,c in centers.items())
    en_yakin,name = uzakliklar[0]
    # İlk iki tahmin çok yakınsa hareketin adını boş bırakıyorum.
    return name if en_yakin<1.2 and uzakliklar[1][0]-en_yakin>.12 else None
