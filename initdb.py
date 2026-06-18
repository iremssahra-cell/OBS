import sqlite3

def init_db():
    conn = sqlite3.connect('obs.db')
    cursor = conn.cursor()
    
    cursor.execute("DROP TABLE IF EXISTS kullanicilar")
    cursor.execute("DROP TABLE IF EXISTS dersler")
    cursor.execute("DROP TABLE IF EXISTS ogrenci_dersleri")
    
    # 1. Kullanıcılar Tablosu
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS kullanicilar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            ad_soyad TEXT NOT NULL,
            rol TEXT NOT NULL
        )
    ''')
    
    # 2. Dersler Tablosu
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS dersler (
            ders_kodu TEXT PRIMARY KEY,
            ders_adi TEXT NOT NULL,
            haftalik_saat INTEGER NOT NULL,
            akts INTEGER NOT NULL,
            hoca_id INTEGER,
            FOREIGN KEY(hoca_id) REFERENCES kullanicilar(id)
        )
    ''')
    
    # 3. Öğrenci Ders Takip Tablosu
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ogrenci_dersleri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ogrenci_id INTEGER,
            text_ders_kodu TEXT,
            ders_kodu TEXT,
            vize REAL DEFAULT -1,
            final REAL DEFAULT -1,
            katilinan_saat INTEGER DEFAULT 0,
            FOREIGN KEY(ogrenci_id) REFERENCES kullanicilar(id),
            FOREIGN KEY(ders_kodu) REFERENCES dersler(ders_kodu)
        )
    ''')
    
    kullanicilar = [
        ('gamze.kahya', 'gamze123', 'Öğr. Gör. Gamze Ege Kahya', 'hoca'),
        ('sumeyye.korkmaz', 'sumeyye123', 'Öğr. Gör. Sümeyye Korkmaz Sarıcalar', 'hoca'),
        ('tugrul.durak', 'tugrul123', 'Öğr. Gör. Tuğrul Durak', 'hoca'),
        ('admin', 'admn123', 'Sistem Yöneticisi', 'admin'),    
        ('2526016026', 'irem123', 'İrem Sahra Sezer', 'ogrenci'),
        ('2526016013', 'ela123', 'Ela Irmak Şahingöz', 'ogrenci'),
        ('2526016018', 'yaren123', 'Yaren Sarıkaya', 'ogrenci')
    ]
    
    for username, password, ad_soyad, rol in kullanicilar:
        cursor.execute('INSERT OR IGNORE INTO kullanicilar (username, password, ad_soyad, rol) VALUES (?, ?, ?, ?)',
                       (username, password, ad_soyad, rol))
    
    conn.commit()
    
    cursor.execute("SELECT id FROM kullanicilar WHERE username='gamze.kahya'")
    gamze_id = cursor.fetchone()[0]
    cursor.execute("SELECT id FROM kullanicilar WHERE username='sumeyye.korkmaz'")
    sumeyye_id = cursor.fetchone()[0]
    cursor.execute("SELECT id FROM kullanicilar WHERE username='tugrul.durak'")
    tugrul_id = cursor.fetchone()[0]
    
    dersler = [
        ('WTK 1108', 'SEO ve Analitik', 4, 5, gamze_id),
        ('WTK 1102', 'İleri Programlama', 3, 4, gamze_id),
        ('WTK 1204', 'Mobil Programlama', 4, 5, sumeyye_id),
        ('WTK 1106', 'Veritabanı Yönetim Sistemleri', 4, 4, sumeyye_id),
        ('WTK 1210', 'Ağ Temelleri', 4, 5, tugrul_id),
        ('WTK 1104', 'Duyarlı Web Tasarımı', 4, 4, tugrul_id),
        ('ADS 1424', 'Portfolyo Tasarımı', 2, 3, tugrul_id)
    ]
    
    for ders_kodu, ders_adi, saat, akts, h_id in dersler:
        cursor.execute('INSERT OR REPLACE INTO dersler (ders_kodu, ders_adi, haftalik_saat, akts, hoca_id) VALUES (?, ?, ?, ?, ?)',
                       (ders_kodu, ders_adi, saat, akts, h_id))
        
        cursor.execute("SELECT id FROM kullanicilar WHERE rol='ogrenci'")
        tum_ogrenciler = cursor.fetchall()
        
        for ogrenci in tum_ogrenciler:
            ogrenci_id_db = ogrenci[0]
            cursor.execute('INSERT OR IGNORE INTO ogrenci_dersleri (ogrenci_id, ders_kodu, katilinan_saat) VALUES (?, ?, ?)',
                           (ogrenci_id_db, ders_kodu, saat * 12))
            
    conn.commit()
    conn.close()
    print("Süper! Veritabanı başarıyla hazırlandı.")

if __name__ == '__main__':
    init_db()