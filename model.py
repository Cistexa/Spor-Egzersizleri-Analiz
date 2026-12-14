"""Tekrar özellikleri ve standart kütüphane ile lojistik regresyon."""
import csv
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "model.json"
NAMES = ("sinav", "mekik", "curl", "lateral", "press")
# Her egzersiz için hareket açısının alt/üst ucu ve hizalama sapması.
# Bunlar ders demosu için seçilmiş etiketleme varsayımlarıdır.
LIMITS = {"sinav": (105, 150, 18), "mekik": (45, 135, 28),
          "curl": (65, 145, 22), "lateral": (105, 150, 36), "press": (35, 85, 18)}


def sapmalari_hesapla(samples, name):
    lo, hi, error = samples
    a, b, c = LIMITS[name]
    # Sınırın içindeysek sapma sıfır. Her 10 derecelik aşım girdiye 1 ekliyor.
    return [max(0, lo-a)/10, max(0, b-hi)/10, max(0, error-c)/10]


def form_puani(weights, x):
    z = weights[0] + sum(w*v for w, v in zip(weights[1:], x))
    return 1/(1+math.exp(-max(-50, min(50, z))))


def ornek_uret(name, rng, count):
    a, b, c = LIMITS[name]
    for _ in range(count):
        raw = [a+rng.uniform(-25, 25), b+rng.uniform(-25, 25),
               max(0, c+rng.uniform(-18, 25))]
        yield sapmalari_hesapla(raw, name), int(raw[0]<=a and raw[1]>=b and raw[2]<=c)


def modeli_egit():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    rng = random.Random(42)
    models = {}
    for name in NAMES:
        rows = list(ornek_uret(name, rng, 2500))
        real = []
        if args.csv:
            with args.csv.open(encoding="utf8") as stream:
                for r in csv.DictReader(stream):
                    if r["hareket"] == name:
                        real.append((sapmalari_hesapla([float(r[k]) for k in ("min","max","sapma")], name), int(r["etiket"])))
        if real:
            rows.extend(rng.choices(real, k=len(rows)))
        # İlk değer sabit terim, diğer üçü açı sapmalarının ağırlıkları.
        w = [0.0]*4
        for epoch in range(45):
            rng.shuffle(rows)
            for x, y in rows:
                adim = 0.08*(y-form_puani(w,x))
                for i,v in enumerate([1]+x):
                    w[i] += adim*v
        models[name] = w
        test = list(ornek_uret(name, random.Random(73), 1000))
        print(name, "sentetik test", sum((form_puani(w,x)>=0.5)==y for x,y in test), "/ 1000")
    from tanima import merkezleri_hesapla
    merkezleri_hesapla()
    MODEL.write_text(json.dumps(models, indent=2), encoding="utf8")


if __name__ == "__main__":
    modeli_egit()
