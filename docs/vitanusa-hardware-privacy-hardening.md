# VitaNusa — Hardware & OS Privacy Hardening (Checklist)

> Dokumen ini memisahkan **fakta teknis** dari **spekulasi**. Tujuannya edukasi & verifikasi, bukan klaim berlebihan. Konten ini bukan nasihat hukum/keamanan profesional.

## 0. Model ancaman (baca dulu)

- **Fakta:** kill switch fisik, Coreboot, Tails/Qubes, blacklist modul kernel, udev deny, PipeWire null sink, dan deteksi kebocoran metadata adalah teknik nyata dan dapat diverifikasi.
- **Spekulasi (bukan fakta):** klaim "satu-satunya alasan vendor tidak menjual kill switch adalah tiga letter agencies" atau "orang yang terlalu bersih jadi sinyal di database" adalah narasi niat yang **tidak dapat diverifikasi**. Perlakukan sebagai hipotesis, bukan temuan.
- **Prinsip:** jangan mengorbankan kegunaan demi keamanan yang tidak terukur. "Tidak punya network stack = tidak kepakai" adalah kompromi nyata.

## 1. Hardware kill switch (fisik, non-remote)

1. Perangkat bekas dengan Coreboot (mis. ThinkPad) — verifikasi dukungan di daftar hardware Coreboot.
2. Flash Coreboot **tanpa blob** (build bebas-blob bila tersedia).
3. Solder **dua saklar mikro fisik**: satu di jalur data mikrofon, satu di jalur kamera. Hanya bisa diputus manual, tanpa sinyal digital yang bisa di-remote-trigger.
4. **LED indikator** yang hanya menyala saat saklar benar-benar terbuka (hard-wired ke jalur daya, bukan software) agar tidak bisa dipalsukan.
5. Verifikasi: `lsusb`, `dmesg`, dan uji fisik (buka/tutup saklar → LED & device hilang/muncul).

## 2. OS minimal

1. Alpine Linux + musl (atau setara minimal).
2. Nonaktifkan **semua DMA** (mis. kernel `iommu=force`, `intel_iommu=on`, dan matikan DMA per-peripheral bila memungkinkan).
3. Audit tiap peripheral: `lsusb -t`, `dmesg | grep -i 'dma\|uvc\|snd'`.
4. Hanya pasang paket yang benar-benar dipakai.

## 3. Software-only hardening (tanpa hardware)

1. Boot dari **live USB** (Tails atau Qubes) yang tidak menyentuh disk internal → tanpa jejak di disk.
2. Kernel parameter blacklist modul:
   - `modprobe.blacklist=uvcvideo`
   - `modprobe.blacklist=snd-usb-audio`
3. **udev rules** deny akses:
   - `TAG=="systemd", ENV{ID_MM_DEVICE_IGNORE}="1"` untuk modem, dan
   - aturan `MODE="000"` / `OWNER="root"` untuk `/dev/video*` dan `/dev/snd*`.
4. **PipeWire null sink** untuk mikrofon yang ter-bypass: app mengira mic ada, data menuju ruang kosong.
   - `pactl load-module module-null-sink sink_name=mic_null`
   - arahkan default source ke `mic_null.monitor` bila perlu.
5. Verifikasi: `ls -l /dev/video* /dev/snd*`, `pactl list sources short`.

## 4. Deteksi kebocoran metadata (riset Wireshark+)

Wireshark biasa sering lolos dari sinyal halus. Perluas ke:

- **Timing & size analysis:** pola ukuran paket & interval yang konsisten (beacon) walau payload terenkripsi.
- **DNS & SNI:** query DNS dan SNI TLS yang membocorkan tujuan walau HTTPS.
- **Beaconing:** koneksi periodik ke domain yang sama (telemetri).
- **Off-path / side-channel:** korelasi waktu respons, retry, dan keep-alive.
- **Verifikasi:** tangkap dua titik (host & gateway), bandingkan; gunakan `tshark` + skrip analisis ukuran/waktu.

## 5. Batas yang jujur

- Firmware di bawah OS tetap bisa menjadi vektor; mitigasi (Coreboot, IOMMU, no-DMA) menutup banyak jalur, bukan semua.
- Software-only selalu kompromi; hardware kill switch adalah satu-satunya pemutusan yang dapat diverifikasi secara fisik.
- Setiap langkah harus **diuji**, bukan diasumsikan. Catat hasil `lsusb`/`dmesg`/LED di jurnal.

## 6. Rujukan verifikasi

- Coreboot hardware support list.
- Tails / Qubes documentation (live boot, amd64, VT-x/AMD-V).
- PipeWire & ALSA documentation (null sink, blacklist).
- Wireshark/tshark display filters untuk `dns`, `tls.handshake.extensions_server_name`, `frame.time_delta`.