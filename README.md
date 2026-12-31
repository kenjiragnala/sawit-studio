# SAWIT Studio — Render Docker build

Aplikasi web FastAPI untuk Android dengan tiga area: generator storyboard berbasis template offline, render demo 3D Blender, dan membuat scene `.blend` dengan video sebagai reference plate.

## Deploy ke Render (gratis untuk uji coba)

1. Upload **seluruh isi ZIP** ke repository GitHub (atau GitLab/Bitbucket) pada root repository.
2. Buka https://dashboard.render.com/ dan pilih **New → Blueprint**.
3. Hubungkan repository tadi. Render akan membaca `render.yaml`.
4. Pastikan service `sawit-studio` menggunakan plan **Free**, lalu deploy.
5. Buka URL `https://sawit-studio.onrender.com` (atau URL yang dibuat Render).

Alternatif: **New → Web Service**, hubungkan repo, pilih **Docker**, lalu plan **Free**. Pastikan Dockerfile berada di root. App mendengarkan `PORT` yang disediakan Render (default 10000).

## Batas paket gratis Render — penting

- Free web service tidur setelah 15 menit tanpa trafik dan perlu sekitar satu menit untuk bangun kembali.
- Filesystem bersifat sementara: file upload, hasil `.blend`, dan MP4 dapat hilang ketika service tidur/restart/redeploy. Jangan jadikan tempat penyimpanan permanen.
- Free instance memiliki RAM 512 MB. Blender dapat kehabisan memori atau gagal saat render; aplikasi web/storyboard mungkin tetap bisa dibuka. Render video berat tidak dijamin berjalan di paket gratis.
- Batas upload default di paket ini 50 MB.

Dokumentasi: https://render.com/docs/free, https://render.com/docs/docker, https://render.com/docs/blueprint-spec.

## Fitur dan batas kemampuan

- Storyboard offline berbasis template; **bukan LLM/AI generatif**.
- Render demo Blender menghasilkan MP4 sederhana.
- Video ke Blender menyimpan video sebagai tekstur/reference plate pada plane dengan kamera, lampu, dan lantai yang dapat diedit. **Tidak merekonstruksi objek video menjadi model 3D otomatis.**

## Lokal

```bash
docker build -t sawit-studio .
docker run --rm -p 10000:10000 -e PORT=10000 sawit-studio
```

Buka `http://localhost:10000`; health check `/health`; API docs `/docs`.
