import argparse
import csv
import json
import math

from collections import deque
from statistics import median

from model import LIMITS, MODEL, NAMES, ROOT, sapmalari_hesapla, form_puani


def aci_hesapla(a, b, c):
    # Açıyı ortadaki noktadan ölçüyorum. Mesela şınavda b dirsek.
    u = (a[0]-b[0], a[1]-b[1])
    v = (c[0]-b[0], c[1]-b[1])
    norm = math.hypot(*u)*math.hypot(*v)
    if norm < 1:
        raise ValueError("Yetersiz goruntu")
    return math.degrees(math.acos(max(-1, min(1, (u[0]*v[0]+u[1]*v[1])/norm))))


def hareketi_olc(points, name):
    s,e,w,h,k,a = points
    if name == "sinav":
        return aci_hesapla(s,e,w), 180-aci_hesapla(s,h,a)
    if name == "lateral":
        return 180-aci_hesapla(e,s,h), 180-aci_hesapla(s,e,w)
    if name == "press":
        tilt = math.degrees(math.atan2(abs(s[0]-h[0]), h[1]-s[1]))
        return 180-aci_hesapla(s,e,w), tilt
    if name == "curl":
        return aci_hesapla(s,e,w), aci_hesapla(e,s,h)
    return aci_hesapla(s,h,k), abs(aci_hesapla(h,k,a)-90)


class TekrarSayaci:
    def __init__(self):
        self.sifirla()

    def sifirla(self):
        self.son_acilar = deque(maxlen=3)
        self.baslangic_acisi = self.en_dusuk_aci = None
        self.sapmalar = []
        self.inis_basladi = False

    def guncelle(self, value, error):
        # Tek karedeki sıçrama sayacı yanıltmasın diye son üç açının ortancasını alıyorum.
        self.son_acilar.append(value)
        v = median(self.son_acilar)
        if self.baslangic_acisi is None or (not self.inis_basladi and v >= self.baslangic_acisi):
            self.baslangic_acisi = self.en_dusuk_aci = v
            self.sapmalar = []
        self.sapmalar.append(error)
        self.en_dusuk_aci = min(self.en_dusuk_aci, v)
        if self.baslangic_acisi-v >= 25:
            self.inis_basladi = True
        # Yarım tekrarı saymamak için başlangıç açısına dönüşü bekliyorum.
        if self.inis_basladi and v >= self.baslangic_acisi-10 and v-self.en_dusuk_aci >= 22:
            raw = [self.en_dusuk_aci, max(v,self.baslangic_acisi), sorted(self.sapmalar)[int(.9*(len(self.sapmalar)-1))]]
            self.sifirla()
            return raw


def poz_takibini_baslat(mp):
    # Klasör adında Türkçe karakter olunca MediaPipe modeli bulamadı. Windows kısa yolunu kullanıyorum.
    import os
    if os.name == "nt":
        import ctypes
        from mediapipe.python import solution_base
        path = solution_base.__file__
        if not path.isascii():
            buf = ctypes.create_unicode_buffer(32768)
            if ctypes.windll.kernel32.GetShortPathNameW(path, buf, len(buf)):
                solution_base.__file__ = buf.value
    return mp.solutions.pose.Pose(model_complexity=1)


LABELS = {"sinav":"Şınav","mekik":"Mekik","curl":"Dambıl curl",
          "lateral":"Lateral raise","press":"Shoulder press"}
WARNINGS = {"sinav":"Kalca hizasini kontrol et","mekik":"Diz acisini kontrol et",
            "curl":"Ust kol govdeden uzak","lateral":"Dirsek fazla bukuldu",
            "press":"Govdeyi dik tut"}


def videoyu_tani(cap, cv2, mp):
    from tanima import hareket_tahmin_et
    rows = []
    # Dosya boyunca eşit aralıklı kareler, ilk hazırlık pozuna bağımlılığı azaltır.
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    stride = max(1, total//180)
    side_ids = ((11,13,15,23),(12,14,16,24))
    with poz_takibini_baslat(mp) as pose:
        index = 0
        while cap.grab():
            index += 1
            if (index-1)%stride:
                continue
            ok,frame = cap.retrieve()
            if not ok:
                continue
            pts = pose.process(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).pose_landmarks
            if not pts:
                continue
            side = max(side_ids,key=lambda ids:min(pts.landmark[i].visibility for i in ids))
            if min(pts.landmark[i].visibility for i in side)<.60:
                continue
            height,width = frame.shape[:2]
            s,e,w,h = [(pts.landmark[i].x*width,pts.landmark[i].y*height) for i in side]
            try:
                tilt = math.degrees(math.atan2(abs(s[0]-h[0]),h[1]-s[1]))
                rows.append([tilt,aci_hesapla(s,e,w),aci_hesapla(e,s,h),(s[1]-w[1])/max(1,math.dist(s,h))])
            except ValueError:
                continue
    return hareket_tahmin_et(rows)


def sonucu_goster(message):
    import ctypes
    print(message,flush=True)
    ctypes.windll.user32.MessageBoxW(0,message,"Video analizi",0x40)


def main():
    import cv2
    import mediapipe as mp
    p = argparse.ArgumentParser()
    p.add_argument("hareket", choices=(*NAMES,"auto"))
    p.add_argument("--kamera", type=int, default=0)
    p.add_argument("--video")
    p.add_argument("--etiket", type=int, choices=(0,1))
    args = p.parse_args()
    automatic = args.hareket=="auto"
    if automatic and not args.video:
        p.error('auto secimi video gerektirir')
    cap = cv2.VideoCapture(args.video or args.kamera)
    if not cap.isOpened():
        raise SystemExit("Kamera veya video acilamadi.")
    if automatic:
        try:
            args.hareket = videoyu_tani(cap,cv2,mp)
        finally:
            cap.release()
        if not args.hareket:
            sonucu_goster("Hareket belirlenemedi. Tek kişinin bir hareketi birkaç kez yaptığı, eklemlerin görünür olduğu bir video seç.")
            return
        cap = cv2.VideoCapture(args.video)
        if not cap.isOpened():
            raise SystemExit("Video yeniden açılamadı.")
    weights = json.loads(MODEL.read_text())[args.hareket]
    correct = 0
    finished = False
    from rehber import HareketRehberi
    rehber = HareketRehberi(args.hareket)
    sayac = TekrarSayaci()
    side = None
    count = 0
    status = "Baslangic konumundan bir tekrar yap"
    try:
        with poz_takibini_baslat(mp) as pose:
            while True:
                ok, frame = cap.read()
                if not ok:
                    finished = True
                    break
                result = pose.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                pts = result.pose_landmarks
                height,width = frame.shape[:2]
                visible = False
                live_warning = None
                if pts:
                    sides = [[11,13,15,23,25,27],[12,14,16,24,26,28]]
                    def gorunurluk(ids):
                        relevant = ids if args.hareket=="sinav" else (ids[:4] if args.hareket in ("curl","lateral","press") else [ids[i] for i in (0,3,4,5)])
                        return min(pts.landmark[i].visibility for i in relevant)
                    side = side or max(sides,key=gorunurluk)
                    visible = gorunurluk(side) >= .6
                    if visible:
                        mp.solutions.drawing_utils.draw_landmarks(frame,pts,mp.solutions.pose.POSE_CONNECTIONS)
                        xy = [(pts.landmark[i].x*width,pts.landmark[i].y*height) for i in side]
                        try:
                            value, error = hareketi_olc(xy, args.hareket)
                            raw = sayac.guncelle(value, error)
                            if error > LIMITS[args.hareket][2]:
                                live_warning = WARNINGS[args.hareket]
                        except ValueError:
                            visible = False
                            raw = None
                        if raw:
                            count += 1
                            x = sapmalari_hesapla(raw,args.hareket)
                            reasons = ["Hareket derinligi az","Baslangic acisi dar",
                                       WARNINGS[args.hareket]]
                            status = "Dogru" if form_puani(weights,x)>=.5 else "Yanlis - "+reasons[x.index(max(x))]
                            correct += int(status == 'Dogru')
                            if args.etiket is not None:
                                path = ROOT/"tekrarlar.csv"
                                with path.open("a",newline="",encoding="utf8") as f:
                                    writer = csv.writer(f)
                                    if f.tell()==0:
                                        writer.writerow(["hareket","min","max","sapma","etiket"])
                                    writer.writerow([args.hareket,*raw,args.etiket])
                if not visible:
                    sayac.sifirla()
                    side = None
                    live_warning = "Eklemler kadrajda olsun"
                cv2.putText(frame,f"{LABELS[args.hareket] if args.hareket in ('press','lateral') else args.hareket} | {count} | {live_warning or status}",(10,32),cv2.FONT_HERSHEY_SIMPLEX,.62,(0,230,255),2)
                rehber.ciz(frame)
                cv2.imshow("Egzersiz - Q ile cik",frame)
                if cv2.waitKey(1)&255 in (27,ord("q")):
                    break
    finally:
        cap.release()
        cv2.destroyAllWindows()
    if automatic and finished:
        summary = (f"{count} tamamlanan tekrar. Doğru: {correct}   Hatalı: {count-correct}"
                   if count else "Tam tekrar algılanamadı. Form değerlendirilemedi.")
        sonucu_goster(f"Tahmin edilen hareket: {LABELS[args.hareket]}\n{summary}")


if __name__ == "__main__":
    main()
