import mysql.connector
import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "betülfidan2727",  
    "database": "demo"
}
TABLE_NAME = "personel_verisi_buyuk"
ROW_COUNT = 24000
ANOMALY_COUNT = 1000  # 1000 adet hatalı kayıt

def generate_large_dataset():
    print(f"{ROW_COUNT} adet veri üretiliyor... (Normal + Anomaliler)")
    
    # --- NORMAL VERİ HAVUZU ---
    departmanlar = ['İnsan Kaynakları', 'Bilgi Teknolojileri', 'Muhasebe', 'Satış', 'Pazarlama', 'Lojistik', 'Üretim']
    sehirler = ['İstanbul', 'Ankara', 'İzmir', 'Bursa', 'Antalya', 'Adana', 'Trabzon', 'Eskişehir']
    
    data = []
    
    # 1. ADIM: NORMAL VERİ ÜRETİMİ (23.000 Adet)
    normal_count = ROW_COUNT - ANOMALY_COUNT
    for i in range(normal_count):
        data.append({
            'tc_kimlik': str(random.randint(10000000000, 99999999999)),
            'ad_soyad': f"Personel {i}",
            'departman': random.choice(departmanlar),
            'yas': random.randint(22, 60),  # Normal yaş
            'maas': random.randint(25000, 85000), # Normal maaş
            'sehir': random.choice(sehirler),
            'tarih': datetime.now() - timedelta(days=random.randint(0, 1000)),
            'gercek_durum': 'Normal'
        })

    # 2. ADIM: ANOMALİ ENJEKSİYONU (1.000 Adet)
    print(f"{ANOMALY_COUNT} adet anomali (Eksik, Saçma, Uçuk) ekleniyor...")
    
    sacma_departmanlar = ['Karpuz', 'Uzay İstasyonu', 'Tostçu', 'Gladyatör', 'Batman', 'Boş İşler Md.']
    
    for i in range(ANOMALY_COUNT):
        hata_turu = random.choice(['eksik_yas', 'sacma_dept', 'sayisal_ucuk'])
        
        row = {
            'tc_kimlik': str(random.randint(10000000000, 99999999999)),
            'ad_soyad': f"Hatalı Kayıt {i}",
            'departman': random.choice(departmanlar),
            'yas': random.randint(22, 60),
            'maas': random.randint(25000, 85000),
            'sehir': random.choice(sehirler),
            'tarih': datetime.now() - timedelta(days=random.randint(0, 365)),
            'gercek_durum': 'Anomali'
        }
        
        # --- SENARYO 1: EKSİK VERİ (Null Değer) ---
        if hata_turu == 'eksik_yas':
            row['yas'] = None  # Veri tabanına NULL olarak gidecek
            row['gercek_durum'] = 'Anomali (Eksik Veri - Yaş)'
            
        # --- SENARYO 2: KATEGORİK ANOMALİ (Saçma Departman) ---
        elif hata_turu == 'sacma_dept':
            row['departman'] = random.choice(sacma_departmanlar)
            row['gercek_durum'] = f"Anomali (Kategorik - {row['departman']})"
            
        # --- SENARYO 3: SAYISAL ANOMALİ (Uçuk Maaş veya Yaş) ---
        elif hata_turu == 'sayisal_ucuk':
            if random.random() > 0.5:
                row['maas'] = random.randint(500000, 2000000) # 2 Milyon maaş
                row['gercek_durum'] = 'Anomali (Aşırı Maaş)'
            else:
                row['yas'] = random.randint(120, 150) # 150 Yaşında
                row['gercek_durum'] = 'Anomali (Aşırı Yaş)'
        
        data.append(row)
    
    # Verileri karıştır (Hatalar aralara dağılsın)
    random.shuffle(data)
    return pd.DataFrame(data)

def save_to_db_v2(df):
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Tabloyu oluştur (Eski varsa sil)
        cursor.execute(f"DROP TABLE IF EXISTS {TABLE_NAME}")
        
        # DİKKAT: 'yas' sütununa NULL izni veriyoruz!
        create_query = f"""
        CREATE TABLE {TABLE_NAME} (
            id INT AUTO_INCREMENT PRIMARY KEY,
            tc_kimlik VARCHAR(11),
            ad_soyad VARCHAR(100),
            departman VARCHAR(50),
            yas INT NULL, 
            maas FLOAT,
            sehir VARCHAR(50),
            tarih DATETIME,
            gercek_durum VARCHAR(100)
        )
        """
        cursor.execute(create_query)
        print(f"Tablo oluşturuldu: {TABLE_NAME}")
        
        # Veriyi Hazırla (None değerler SQL NULL olacak)
        data_to_insert = []
        for _, row in df.iterrows():
            val_yas = row['yas']
            if pd.isna(val_yas): # Pandas NaN ise Python None yap
                val_yas = None
            else:
                val_yas = int(val_yas)
                
            data_to_insert.append((
                row['tc_kimlik'],
                row['ad_soyad'],
                row['departman'],
                val_yas,
                row['maas'],
                row['sehir'],
                row['tarih'].strftime('%Y-%m-%d %H:%M:%S'),
                row['gercek_durum']
            ))
            
        # Toplu Yükleme (Batch Insert)
        sql = f"""
        INSERT INTO {TABLE_NAME} 
        (tc_kimlik, ad_soyad, departman, yas, maas, sehir, tarih, gercek_durum) 
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        batch_size = 2000
        total = len(data_to_insert)
        print("Veritabanına aktarılıyor...")
        
        for i in range(0, total, batch_size):
            batch = data_to_insert[i:i+batch_size]
            cursor.executemany(sql, batch)
            conn.commit()
            print(f"%{int((i+batch_size)/total*100)} tamamlandı...")
            
        print("✅ İŞLEM TAMAM! Veriler 'personel_verisi_buyuk' tablosuna yüklendi.")
        conn.close()
        
    except Exception as e:
        print(f"❌ HATA OLUŞTU: {e}")

# --- ÇALIŞTIR ---
if __name__ == "__main__":
    df_personel = generate_large_dataset()
    save_to_db_v2(df_personel)