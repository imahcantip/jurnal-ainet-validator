# Aplikasi Validator Dokumen

Aplikasi web modern yang memvalidasi dokumen menggunakan analisis NLP (Natural Language Processing) dan Regular Expression. Unggah dua dokumen (template dan target) untuk membandingkan struktur dan kesamaan konten.

## Fitur

- 📄 **Unggah File**: Dukungan untuk file `.txt` dan `.docx`
- 🔍 **Analisis Regex**: Mendeteksi bagian jurnal (Judul, Abstrak, Pendahuluan, dll.)
- 🤖 **Pemrosesan NLP**: Kesamaan konten menggunakan TF-IDF dan cosine similarity
- 📊 **Hasil Visual**: Dashboard interaktif dengan skor dan progress bar
- 🎨 **UI Modern**: Desain responsif dengan TailwindCSS
- ⚡ **Pemrosesan Real-time**: Analisis dan feedback instan

## Tujuan Aplikasi

Aplikasi ini dibuat untuk:
1. Memvalidasi struktur dokumen jurnal terhadap template yang diharapkan
2. Menganalisis kesamaan konten menggunakan teknologi NLP
3. Memberikan feedback yang dapat ditindaklanjuti untuk perbaikan dokumen
4. Menyediakan interface yang user-friendly untuk proses validasi

## Stack Teknologi

### Backend
- **Flask** - Framework web
- **python-docx** - Pemrosesan dokumen Word
- **NLTK** - Natural language processing
- **scikit-learn** - Machine learning dan analisis teks
- **Regular Expressions** - Pattern matching untuk struktur dokumen

### Frontend
- **HTML5** - Struktur
- **TailwindCSS** - Styling
- **Vanilla JavaScript** - Interaktivitas
- **Font Awesome** - Ikon

## Instalasi

1. **Clone atau download proyek**
   ```bash
   git clone <repository-url>
   cd validatorDoc
   ```

2. **Install dependensi Python**
   ```bash
   pip install -r requirements.txt
   ```

3. **Jalankan aplikasi**
   ```bash
   python app.py
   ```

4. **Akses aplikasi**
   Buka browser dan navigasi ke: `http://localhost:5000`

## Cara Penggunaan

### Langkah 1: Unggah Dokumen
- **Dokumen Template**: Unggah struktur dokumen yang diharapkan
- **Dokumen Target**: Unggah dokumen yang ingin divalidasi

### Langkah 2: Analisis
Klik "Analisis Dokumen" untuk memulai proses validasi.

### Langkah 3: Review Hasil
Aplikasi akan menampilkan:
- **Skor Kecocokan Keseluruhan**: Kombinasi tertimbang dari kesamaan struktur dan konten
- **Skor Struktur**: Seberapa baik bagian dokumen cocok dengan template
- **Skor Konten**: Kesamaan semantik antara dokumen
- **Analisis Bagian**: Rincian detail bagian yang ditemukan/hilang
- **Feedback**: Rekomendasi yang dapat ditindaklanjuti untuk perbaikan

## File Sampel

Proyek ini menyertakan file sampel untuk testing:
- `sample_template.txt` - Contoh dokumen template
- `sample_target.txt` - Contoh dokumen target (hilang beberapa bagian)

## Bagian Dokumen yang Terdeteksi

Aplikasi dapat mengidentifikasi bagian jurnal berikut:
- Judul/Heading
- Abstrak/Ringkasan
- Pendahuluan
- Metodologi/Metode
- Hasil/Diskusi
- Kesimpulan
- Referensi/Bibliografi

## Dokumentasi API

### POST `/upload`
Unggah dan analisis dua dokumen.

**Parameter:**
- `template` (file): Dokumen template (.txt atau .docx)
- `target` (file): Dokumen untuk divalidasi (.txt atau .docx)

**Response:**
```json
{
  "success": true,
  "results": {
    "overall_score": 75.2,
    "structure_score": 85.7,
    "content_score": 68.4,
    "template_sections": {...},
    "target_sections": {...},
    "missing_sections": ["Conclusion"],
    "feedback": [...],
    "template_word_count": 245,
    "target_word_count": 198
  }
}
```

## Struktur Proyek

```
validatorDoc/
├── app.py                 # Aplikasi Flask utama
├── requirements.txt       # Dependensi Python
├── README.md             # File ini
├── sample_template.txt   # Template contoh
├── sample_target.txt     # Dokumen target contoh
├── templates/
│   └── index.html        # Interface web utama
└── uploads/              # Penyimpanan file sementara (auto-created)
```

## Konfigurasi

Aplikasi menggunakan pengaturan default berikut:
- **Ukuran file maksimal**: 16MB
- **Format yang diizinkan**: .txt, .docx
- **Host**: 0.0.0.0 (dapat diakses dari jaringan)
- **Port**: 5000
- **Mode debug**: Diaktifkan

## Algoritma Penilaian

### Perhitungan Skor Keseluruhan
```
Skor Keseluruhan = (Skor Struktur × 0.4) + (Skor Konten × 0.6)
```

### Skor Struktur
Berdasarkan persentase bagian template yang ditemukan dalam dokumen target.

### Skor Konten
Dihitung menggunakan vektorisasi TF-IDF dan cosine similarity antara teks yang telah diproses.

## Preprocessing Teks

1. Konversi ke huruf kecil
2. Hapus tanda baca dan karakter khusus
3. Tokenisasi menjadi kata-kata
4. Hapus stopwords bahasa Inggris
5. Filter kata yang kurang dari 3 karakter

## Troubleshooting

### Masalah Umum

**Error "Module not found":**
```bash
pip install -r requirements.txt
```

**Data NLTK tidak ditemukan:**
Aplikasi secara otomatis mengunduh data NLTK yang diperlukan pada run pertama.

**Port sudah digunakan:**
Ubah port di `app.py`:
```python
app.run(debug=True, host='0.0.0.0', port=5001)
```

**Error upload file:**
- Pastikan file di bawah 16MB
- Hanya format .txt dan .docx yang didukung
- Periksa permission file

## Pengembangan Selanjutnya

- [ ] Dukungan dokumen PDF
- [ ] Export hasil ke PDF
- [ ] Toggle dark mode
- [ ] Pemrosesan dokumen batch
- [ ] Definisi bagian kustom
- [ ] Model NLP lanjutan (BERT, dll.)
- [ ] Autentikasi pengguna
- [ ] Riwayat dokumen

## Lisensi

Proyek ini adalah open source dan tersedia di bawah MIT License.

## Kontribusi

1. Fork repository
2. Buat feature branch
3. Buat perubahan Anda
4. Submit pull request

## Dukungan

Untuk masalah dan pertanyaan, silakan buat issue di repository atau hubungi tim pengembangan.

## Persyaratan Fungsional

### 1. Upload File
- Memungkinkan pengguna mengunggah dua file `.docx` atau `.txt`:
  - `Dokumen Template`
  - `Dokumen untuk Divalidasi`

### 2. Ekstraksi Teks
- Ekstrak teks plain dari `.docx` menggunakan library `python-docx`

### 3. Preprocessing
- Konversi teks ke huruf kecil
- Hapus tanda baca dan simbol
- Terapkan tokenisasi
- Hapus stopwords

### 4. Validasi Regex
- Gunakan Regular Expressions untuk mendeteksi bagian jurnal
- Hitung skor kesamaan struktur

### 5. Pencocokan Konten NLP
- Gunakan kesamaan berbasis kata kunci atau semantik untuk evaluasi konten

## Persyaratan UI

### Frontend
- Halaman HTML responsif dengan TailwindCSS
- Area upload (drag & drop atau input file)
- Panel tampilan hasil dengan skor kesamaan, bagian yang hilang, dan feedback

### Format Output
- Layout yang bersih dan profesional
- Perbedaan dengan kode warna
- Progress bar atau chart untuk kejelasan visual 
