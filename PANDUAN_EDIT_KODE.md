# PANDUAN EDIT KODE - VALIDASI INTEGRITAS & HASH SEGMENTATION

## 📍 LOKASI FILE YANG PERLU DIEDIT

### 1. **VALIDASI INTEGRITAS FILE (File Asli vs File Uji)**

#### A. File Utama: `src/modules/integration/orchestrator.py`
**Method: `compare_files()` (Baris 76-150)**

Ini adalah fungsi utama yang membandingkan dua file:
- **Baris 86-94**: Inisialisasi hasil perbandingan
- **Baris 96-100**: Pengecekan hash cepat (jika identik, langsung return)
- **Baris 102-134**: Perbandingan khusus untuk gambar (grid-based)
- **Baris 136-148**: Perbandingan byte-level untuk semua jenis file

**Yang bisa diedit:**
- Ukuran grid untuk gambar (baris 106-107): `grid_size=(8, 8)` → bisa diubah ke `(16, 16)` untuk lebih detail
- Ukuran block untuk byte-level (di `hash_segmentation.py`): default 4096 bytes

#### B. File UI: `src/gui/compare_window.py`
**Method: `compare_files()` (Baris 196-209) dan `display_results()` (Baris 211-327)**

Ini adalah antarmuka untuk perbandingan:
- **Baris 196-209**: Memanggil orchestrator dan menampilkan hasil
- **Baris 211-327**: Menampilkan hasil perbandingan dengan detail

**Yang bisa diedit:**
- Format laporan (baris 223-321)
- Tampilan visualisasi (baris 329-344)

---

### 2. **IMPLEMENTASI HASH SEGMENTATION**

#### A. File Utama: `src/modules/hash_integrity/hash_segmentation.py`

**Method yang tersedia:**

1. **`calculate_block_hashes()` (Baris 11-38)**
   - Menghitung hash per blok untuk file umum
   - **Parameter yang bisa diubah:**
     - `block_size=4096` (baris 11): Ukuran blok dalam bytes
     - Bisa diubah ke 8192, 16384, dll untuk performa vs detail

2. **`calculate_image_block_hashes()` (Baris 41-93)**
   - Menghitung hash per blok untuk gambar (grid-based)
   - **Parameter yang bisa diubah:**
     - `grid_size=(8, 8)` (baris 41): Ukuran grid (rows, cols)
     - Bisa diubah ke `(16, 16)` untuk lebih detail atau `(4, 4)` untuk lebih cepat

3. **`compare_block_hashes()` (Baris 96-128)**
   - Membandingkan dua set hash blok byte-level
   - **Yang bisa diedit:**
     - Logika perbandingan (baris 113-120)
     - Perhitungan similarity (baris 127)

4. **`compare_image_blocks()` (Baris 131-193)**
   - Membandingkan dua set hash blok gambar
   - **Yang bisa diedit:**
     - Logika perbandingan (baris 164-179)
     - Perhitungan similarity (baris 188)

5. **`visualize_differences()` (Baris 196-226)**
   - Membuat visualisasi overlay merah untuk blok yang berbeda
   - **Yang bisa diedit:**
     - Warna overlay (baris 216-217)
     - Ketebalan border (baris 216)

6. **`create_heatmap()` (Baris 229-267)**
   - Membuat heatmap untuk melihat distribusi perbedaan
   - **Yang bisa diedit:**
     - Warna heatmap (baris 252, 255)
     - Transparansi (baris 252, 255)

---

## 🔧 CONTOH EDIT YANG BISA DILAKUKAN

### Contoh 1: Mengubah Ukuran Grid untuk Analisis Lebih Detail

**File:** `src/modules/integration/orchestrator.py`
**Baris:** 106-107

**Dari:**
```python
blocks1 = self.hash_seg.calculate_image_block_hashes(file1_path, grid_size=(8, 8))
blocks2 = self.hash_seg.calculate_image_block_hashes(file2_path, grid_size=(8, 8))
```

**Ke:**
```python
blocks1 = self.hash_seg.calculate_image_block_hashes(file1_path, grid_size=(16, 16))
blocks2 = self.hash_seg.calculate_image_block_hashes(file2_path, grid_size=(16, 16))
```

### Contoh 2: Mengubah Ukuran Block untuk Byte-Level Analysis

**File:** `src/modules/hash_integrity/hash_segmentation.py`
**Baris:** 11

**Dari:**
```python
def calculate_block_hashes(filepath, block_size=4096):
```

**Ke:**
```python
def calculate_block_hashes(filepath, block_size=8192):
```

### Contoh 3: Menambahkan Validasi Tambahan di compare_files()

**File:** `src/modules/integration/orchestrator.py`
**Baris:** Setelah baris 100

**Tambahkan:**
```python
# Validasi ukuran file
from os.path import getsize
size1 = getsize(file1_path)
size2 = getsize(file2_path)

if size1 != size2:
    results["size_difference"] = abs(size1 - size2)
    results["size_warning"] = "Files have different sizes"
```

---

## 📊 ALUR KERJA VALIDASI INTEGRITAS

1. **User memilih 2 file** → `compare_window.py` → `select_file()`
2. **User klik "ANALYZE DIFFERENCES"** → `compare_window.py` → `compare_files()`
3. **Panggil orchestrator** → `orchestrator.py` → `compare_files()`
4. **Hitung hash SHA-256** → Cek apakah identik
5. **Jika tidak identik:**
   - Untuk gambar: Hitung hash per blok grid → `hash_segmentation.py` → `calculate_image_block_hashes()`
   - Untuk semua file: Hitung hash per blok byte → `hash_segmentation.py` → `calculate_block_hashes()`
6. **Bandingkan blok** → `compare_block_hashes()` atau `compare_image_blocks()`
7. **Generate visualisasi** → `visualize_differences()` atau `create_heatmap()`
8. **Tampilkan hasil** → `compare_window.py` → `display_results()`

---

## ⚠️ CATATAN PENTING

1. **Import yang diperlukan sudah ada** di semua file
2. **Error handling sudah ada** di method-method penting
3. **Visualisasi hanya untuk gambar** - PDF tidak bisa divisualisasikan
4. **Grid size yang lebih besar** = lebih detail tapi lebih lambat
5. **Block size yang lebih kecil** = lebih detail tapi lebih lambat

---

## 🎯 REKOMENDASI EDIT UNTUK OPTIMALISASI

1. **Untuk file besar (>10MB):** Gunakan `block_size=8192` atau lebih besar
2. **Untuk analisis detail:** Gunakan `grid_size=(16, 16)` untuk gambar
3. **Untuk performa cepat:** Gunakan `grid_size=(4, 4)` untuk gambar
4. **Tambahkan progress bar** di `compare_window.py` untuk file besar

---

## 📝 CHECKLIST UNTUK TESTING

- [ ] Test dengan 2 file identik (harus 100% similarity)
- [ ] Test dengan 2 file berbeda (harus <100% similarity)
- [ ] Test dengan gambar (harus ada visualisasi)
- [ ] Test dengan PDF (harus ada byte-level comparison)
- [ ] Test dengan file besar (>10MB)
- [ ] Test dengan file kecil (<100KB)
