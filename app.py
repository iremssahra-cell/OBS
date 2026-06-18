from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3

app = Flask(__name__)
app.secret_key = 'obs_gizli_anahtar_pastel'

def get_db_connection():
    conn = sqlite3.connect('obs.db')
    conn.row_factory = sqlite3.Row
    return conn

def harf_notu_hesapla(vize, final):
    if vize == -1 or final == -1 or vize is None or final is None: 
        return "Girilmedi"
    
    ortalamasi = (vize * 0.4) + (final * 0.6)
    
    if ortalamasi >= 90: return "AA"
    elif ortalamasi >= 85: return "BA"
    elif ortalamasi >= 80: return "BB"
    elif ortalamasi >= 75: return "CB"
    elif ortalamasi >= 70: return "CC"
    elif ortalamasi >= 65: return "DC"
    elif ortalamasi >= 60: return "DD"
    elif ortalamasi >= 50: return "FD"
    else: return "FF"

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM kullanicilar WHERE username = ? AND password = ?', (username, password)).fetchone()
    conn.close()
    
    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['ad_soyad'] = user['ad_soyad']
        session['rol'] = user['rol']
        return redirect(url_for('dashboard'))
    else:
        flash('Kullanıcı adı veya şifre hatalı!', 'danger')
        return redirect(url_for('index'))

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    rol = session['rol']
    user_id = session['user_id']
    
    if rol == 'ogrenci':
        ogrenci_dersleri = conn.execute('''
            SELECT od.*, d.ders_adi, d.haftalik_saat, d.akts, k.ad_soyad as hoca_adi
            FROM ogrenci_dersleri od
            JOIN dersler d ON od.ders_kodu = d.ders_kodu
            JOIN kullanicilar k ON d.hoca_id = k.id
            WHERE od.ogrenci_id = ?
        ''', (user_id,)).fetchall()
        
        islenmis_dersler = []
        toplam_akts_puani = 0
        toplam_akts = 0
        toplam_ders_sayisi = len(ogrenci_dersleri)
        toplam_devamsiz_saat = 0
        
        for row in ogrenci_dersleri:
            ders = dict(row)
            ders['donemlik_toplam_saat'] = ders['haftalik_saat'] * 14
            ders['devamsiz_saat'] = max(0, ders['donemlik_toplam_saat'] - ders['katilinan_saat'])
            toplam_devamsiz_saat += ders['devamsiz_saat']
            
            harf = harf_notu_hesapla(ders['vize'], ders['final'])
            ders['harf_notu'] = harf
            
            katsayi_harita = {
                "AA": 4.0, "BA": 3.5, "BB": 3.0, "CB": 2.5, 
                "CC": 2.0, "DC": 1.5, "DD": 1.0, "FD": 0.5, "FF": 0.0, "Girilmedi": 0.0
            }
            katsayi = katsayi_harita.get(harf, 0.0)
            
            if harf != "Girilmedi":
                toplam_akts_puani += katsayi * ders['akts']
                toplam_akts += ders['akts']
                
            islenmis_dersler.append(ders)
            
        gano = round(toplam_akts_puani / toplam_akts, 2) if toplam_akts > 0 else 0.0
        conn.close()
        return render_template('ogrenci.html', dersler=islenmis_dersler, gano=gano, 
                               toplam_ders=toplam_ders_sayisi, toplam_devamsiz=toplam_devamsiz_saat)
        
    elif rol == 'hoca':
        hocanin_dersleri = conn.execute('SELECT * FROM dersler WHERE hoca_id = ?', (user_id,)).fetchall()
        conn.close()
        return render_template('hoca.html', dersler=hocanin_dersleri)
    
    elif rol == 'admin':
        if request.method == 'POST':
            islem_tipi = request.form.get('islem_tipi')
            
            if islem_tipi == 'ogrenci_ekle':
                username = request.form.get('username')
                password = request.form.get('password')
                ad_soyad = request.form.get('ad_soyad')
                
                try:
                    cursor = conn.execute('INSERT INTO kullanicilar (username, password, ad_soyad, rol) VALUES (?, ?, ?, "ogrenci")',
                                         (username, password, ad_soyad))
                    yeni_ogrenci_id = cursor.lastrowid
                    
                    dersler = conn.execute('SELECT ders_kodu, haftalik_saat FROM dersler').fetchall()
                    for ders in dersler:
                        conn.execute('INSERT INTO ogrenci_dersleri (ogrenci_id, ders_kodu, katilinan_saat) VALUES (?, ?, ?)',
                                     (yeni_ogrenci_id, ders['ders_kodu'], ders['haftalik_saat'] * 12))
                    conn.commit()
                    flash('Öğrenci başarıyla sisteme kaydedildi.', 'success')
                except Exception as e:
                    print("Öğrenci eklenirken hata oluştu:", e)

            elif islem_tipi == 'ders_ekle':
                ders_kodu = request.form.get('ders_kodu')
                ders_adi = request.form.get('ders_adi')
                haftalik_saat = request.form.get('haftalik_saat')
                akts = request.form.get('akts')
                hoca_id = request.form.get('hoca_id')
                
                try:
                    conn.execute('INSERT OR REPLACE INTO dersler (ders_kodu, ders_adi, haftalik_saat, akts, hoca_id) VALUES (?, ?, ?, ?, ?)',
                                 (ders_kodu, ders_adi, haftalik_saat, akts, hoca_id))
                    
                    ogrenciler = conn.execute("SELECT id FROM kullanicilar WHERE rol='ogrenci'").fetchall()
                    for ogrenci in ogrenciler:
                        conn.execute('INSERT OR IGNORE INTO ogrenci_dersleri (ogrenci_id, ders_kodu, katilinan_saat) VALUES (?, ?, ?)',
                                     (ogrenci['id'], ders_kodu, int(haftalik_saat) * 12))
                    conn.commit()
                    flash('Ders başarıyla açıldı ve hoca görevlendirildi.', 'success')
                except Exception as e:
                    print("Ders eklenirken hata oluştu:", e)

        tum_dersler = conn.execute('''
            SELECT d.*, k.ad_soyad as hoca_adi 
            FROM dersler d
            JOIN kullanicilar k ON d.hoca_id = k.id
        ''').fetchall()
        
        hocalar = conn.execute("SELECT id, ad_soyad FROM kullanicilar WHERE rol='hoca'").fetchall()
        toplam_ogrenci = conn.execute("SELECT COUNT(*) FROM kullanicilar WHERE rol='ogrenci'").fetchone()[0]
        toplam_hoca = conn.execute("SELECT COUNT(*) FROM kullanicilar WHERE rol='hoca'").fetchone()[0]
        
        conn.close()
        return render_template('admin.html', dersler=tum_dersler, hocalar=hocalar, ogrenci_sayisi=toplam_ogrenci, hoca_sayisi=toplam_hoca)

@app.route('/hoca/guncelle/<int:kayit_id>', methods=['POST'])
def not_guncelle(kayit_id):
    if 'user_id' not in session or session['rol'] != 'hoca':
        return redirect(url_for('index'))
        
    vize_form = request.form['vize']
    final_form = request.form['final']
    katilinan_saat = int(request.form['katilinan_saat'])
    ders_kodu = request.form['ders_kodu']
    
    vize = float(vize_form) if vize_form != "" else -1
    final = float(final_form) if final_form != "" else -1
    
    conn = get_db_connection()
    conn.execute('''
        UPDATE ogrenci_dersleri 
        SET vize = ?, final = ?, katilinan_saat = ? 
        WHERE id = ?
    ''', (vize, final, katilinan_saat, kayit_id))
    conn.commit()
    conn.close()
    
    flash('Öğrenci bilgileri başarıyla güncellendi.', 'success')
    return redirect(url_for('hoca_ders_detay', ders_kodu=ders_kodu))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/hoca/ders/<ders_kodu>')
def hoca_ders_detay(ders_kodu):
    if 'user_id' not in session or session['rol'] != 'hoca':
        return redirect(url_for('index'))

    conn = get_db_connection()
    ogrenciler = conn.execute('''
        SELECT od.*, k.ad_soyad, d.haftalik_saat
        FROM ogrenci_dersleri od
        JOIN kullanicilar k ON od.ogrenci_id = k.id
        JOIN dersler d ON od.ders_kodu = d.ders_kodu
        WHERE od.ders_kodu = ?
    ''', (ders_kodu,)).fetchall()
    
    ders = conn.execute('SELECT ders_adi FROM dersler WHERE ders_kodu = ?', (ders_kodu,)).fetchone()
    conn.close()
    return render_template('ders_detay.html', ogrenciler=ogrenciler, ders_kodu=ders_kodu, ders=ders)

@app.route('/hoca/yoklama/<ders_kodu>', methods=['POST'])
def yoklama_al(ders_kodu):
    if 'user_id' not in session or session['rol'] != 'hoca':
        return redirect(url_for('index'))
        
    ders_saati = int(request.form.get('ders_saati', 2))
    
    conn = get_db_connection()
    # Dersteki tüm öğrencileri çekiyoruz
    ogrenciler = conn.execute('SELECT ogrenci_id, katilinan_saat FROM ogrenci_dersleri WHERE ders_kodu = ?', (ders_kodu,)).fetchall()
    
    # İstisnasız hepsinin katıldığı saati seçilen ders saati kadar artırıyoruz
    for ogrenci in ogrenciler:
        yeni_saat = ogrenci['katilinan_saat'] + ders_saati
        conn.execute('UPDATE ogrenci_dersleri SET katilinan_saat = ? WHERE ogrenci_id = ? AND ders_kodu = ?', 
                     (yeni_saat, ogrenci['ogrenci_id'], ders_kodu))
            
    conn.commit()
    conn.close()
    
    flash('Yoklama başarıyla işlendi. Tüm öğrencilerin devam saatleri artırıldı.', 'success')
    return redirect(url_for('hoca_ders_detay', ders_kodu=ders_kodu))

if __name__ == '__main__':
    app.run(debug=True)