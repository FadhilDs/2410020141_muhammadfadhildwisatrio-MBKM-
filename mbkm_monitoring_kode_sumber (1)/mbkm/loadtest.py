"""Uji beban sederhana: N pengguna bersamaan, masing-masing login lalu membuka halaman berulang kali."""
import re, sys, time, statistics, threading, requests
BASE, N, ULANG = "http://127.0.0.1:8000", int(sys.argv[1]) if len(sys.argv) > 1 else 50, 10
lat_login, lat_page, galat = [], [], []
lock = threading.Lock()
def pengguna(i):
    s = requests.Session()
    try:
        t0 = time.perf_counter()
        tok = re.search(r'name="csrf_token" value="([0-9a-f]+)"', s.get(BASE + "/login").text).group(1)
        r = s.post(BASE + "/login", data={"email": f"load{i}@contoh.id", "password": "Rahasia123", "csrf_token": tok})
        with lock: lat_login.append(time.perf_counter() - t0)
        if "/dashboard" not in r.url: raise RuntimeError("login gagal")
        for k in range(ULANG):
            for path in ("/dashboard", "/logbook", "/notifikasi"):
                t = time.perf_counter(); rr = s.get(BASE + path)
                with lock:
                    lat_page.append(time.perf_counter() - t)
                    if rr.status_code != 200: galat.append((path, rr.status_code))
    except Exception as e:
        with lock: galat.append(str(e))
th = [threading.Thread(target=pengguna, args=(i,)) for i in range(N)]
t0 = time.perf_counter(); [t.start() for t in th]; [t.join() for t in th]; total = time.perf_counter() - t0
p = lambda a, q: sorted(a)[min(len(a) - 1, int(q * len(a)))]
print(f"pengguna={N} permintaan_halaman={len(lat_page)} galat={len(galat)} durasi_total={total:.1f}s")
print(f"login   : p50={p(lat_login,.5):.2f}s p95={p(lat_login,.95):.2f}s maks={max(lat_login):.2f}s")
print(f"halaman : p50={p(lat_page,.5):.3f}s p95={p(lat_page,.95):.3f}s maks={max(lat_page):.3f}s rata2={statistics.mean(lat_page):.3f}s")
print(f"persen_halaman_di_bawah_3s={100*sum(1 for x in lat_page if x<3)/len(lat_page):.2f}%")
