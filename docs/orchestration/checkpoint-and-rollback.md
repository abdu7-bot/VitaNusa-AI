# Checkpoint & Rollback Contract

Dokumen ini adalah kontrak checkpoint dan rollback untuk autonomous coding,
beserta catatan jujur tentang apa yang sudah dijalankan dan apa yang belum.
Kontrak ini adalah kontrak pemanggil: ia merinci aturan di `.agents/` dan
`tasks/TODO.md` T004, dan tidak menambah aturan baru.

## 1. Mengapa checkpoint dan rollback

`.agents/RULES.md` §Git memerintahkan "Buat checkpoint sebelum perubahan
berisiko" tanpa menentukan mekanismenya. `.agents/WORKFLOW.md` §9 menahan loop
multi-task sampai checkpoint dan rollback tersedia. Tanpa mekanisme, tiga
kegagalan nyata terjadi pada sesi agent:

1. Perubahan yang belum selesai tertinggal di working tree saat task di-drop.
2. Task yang berakhir `BLOCKED` meninggalkan perubahan yang tidak terkontrol dan
   tidak dapat dipulihkan.
3. Kegagalan test atau worker tidak memiliki jalur pemulihan yang tercatat.

Yang ditetapkan di sini adalah mekanisme pemulihan, bukan otomasi autonomous
loop. Pemotongan autonomous multi-task tetap di luar cakupan.

## 2. Artefak

| Artefak | Isi | Kategori |
|---|---|---|
| `scripts/task_checkpoint.py` | Perkakas non-runtime: create, list, verify, restore, rollback, run-validation, blocked-check | `TOOL` |
| `tests/governance/test_task_checkpoint.py` | Test yang membuktikan lima properti T004 dan kasus negatif | `TEST` |
| `tasks/active/T004-checkpoint-and-rollback.md` | Task record, claim, scope, validasi, review | `DOC` |

Perkakas memakai Python standard library saja, tidak menambah dependency, tidak
dipanggil aplikasi, dan tidak dijalankan CI. Letak test di `tests/governance/`
memilih test Python tanpa bergantung pada npm script; menambah npm script berarti
menyentuh `package.json`, yaitu kategori `CONFIG` pada manifest dependency
runtime, dan itu tidak dikerjakan pada T004. Konsekuensinya harus jujur: **test
T004 tidak dijalankan CI**, sama seperti `scripts/check_agent_governance.py` yang
juga hanya dijalankan manual (`.agents/ARCHITECTURE.md` §3.1).

## 3. Model checkpoint

Checkpoint adalah snapshot **berbasis isi**, bukan manipulasi history:

| Aspek | Keputusan |
|---|---|
| Apa yang disimpan | Isi byte, mode file, jenis entri (`file`, `symlink`, `absent`), sha256, ukuran |
| Di mana | Store di luar working tree, default `~/.local/state/vitanusa-agent/checkpoints` |
| Bentuk | `<store>/CP-<TASK-ID>-<NNN>/manifest.json` plus `blobs/<sha256>` |
| Validasi identitas/path | Task ID satu komponen yang aman; path scope menolak parent directory symlink |
| Git | Hanya perintah baca fail-closed (`_run_git_or_raise`): `rev-parse HEAD`, `branch --show-current`, `status --porcelain -z --untracked-files=all`, `ls-files -z`, `ls-files -z --others --ignored --exclude-standard --directory`, `diff --cached --name-only -z` |
| Perintah destruktif | Tidak ada. Perkakas tidak pernah menjalankan `git reset --hard`, `git clean`, `git checkout --`, atau force-push |

Pemilihan snapshot berbasis isi disengaja. `.agents/RULES.md` §Git melarang
perintah destruktif pada file di luar scope, dan stash yang menyatu dengan stash
lain membuat rollback bergantung pada urutan stash yang rapuh. Menyalin isi
memberikan pemulihan yang dapat diverifikasi per file.

### 3.1 Identitas repository dan batas purge

Checkpoint terikat pada repository tempat ia dibuat. `verify`, `restore`,
`rollback`, dan `run-validation` menolak repository yang berbeda, dan CLI tidak
menyediakan opsi untuk memaksa. Root-scope purge (`allow_root_scope_purge=True`)
hanya boleh menghapus path yang secara positif terverifikasi sebagai file baru
yang untracked (`??`), tidak terabaikan (non-ignored), bukan path sensitif
(`.env`, `.env.*`, `*.pem`, `*.key`), bukan direktori bulk-ignored, tidak ada di
baseline checkpoint, dan dibuat di atas baseline modern yang terbukti lengkap
(`baseline_format == "porcelain-z-v1"`, `head` valid, seluruh kode status XY
valid, seluruh path valid sebelum dan sesudah normalisasi, serta
`status_porcelain` identik dengan proyeksi kompatibilitas `status_entries`,
serta `baseline_load_issues` kosong). Manifest legacy (tanpa
`baseline_format == "porcelain-z-v1"`), manifest dengan `status_entries`
atau `status_porcelain` hilang/null/terpotong/tidak sinkron, manifest dengan
`baseline_load_issues` non-kosong atau malformed (termasuk `baseline_format`
`"incomplete"` tanpa `baseline_load_issues` yang valid), manifest dengan kode
status atau path normalisasi tidak valid, maupun manifest legacy berisi path
berkutip/escape (`"` atau `\`) **tidak pernah dianggap baseline valid** —
bahkan bila `head` valid dan `status_porcelain` kosong — sehingga restore dan
root-scope purge gagal-closed (`RollbackError`, status `failed`/`partial`,
`manual_intervention_required=true`, tidak pernah mengklaim sukses) dan
mempertahankan seluruh kandidat purge. Bila `baseline_load_issues` tidak
kosong (dan ikut dipertahankan melalui round-trip `Checkpoint.to_json()` →
`load_checkpoint()`), baik restore (`purge_new=False`) maupun rollback/purge
(`purge_new=True`) selalu gagal-closed (`status="failed"`,
`manual_intervention_required=true`, `restored=()`, `removed=()`). File tracked
(termasuk yang diubah di luar manifest), file staged baru, file ignored (baik
pre-existing maupun baru), direktori/file untracked pra-checkpoint, dan path
dengan baseline tidak lengkap/ambigu **tidak pernah dihapus** oleh purge.
Purge juga ditolak tanpa opt-in eksplisit bila scope mencakup root repository.

### 3.2 Batas kepercayaan (trust boundary) dan risiko manipulasi lokal manifest

Validasi konsistensi struktural (`status_entries`, `status_porcelain`,
`baseline_load_issues`, kode status XY, dan normalisasi path) hanya mendeteksi
kerusakan tidak sengaja, pemotongan, atau ketidaksinkronan antar-representasi;
mekanisme ini **tidak** memberikan keaslian kriptografis.

- **Trust boundary:** Store checkpoint (`DEFAULT_STORE` di luar working tree)
  berada di dalam batas kepercayaan pengguna OS lokal dan izin sistem berkas
  host. Pekerja/proses yang dipercaya untuk menulis ke store yang sama
  secara teoretis dapat memodifikasi `manifest.json` secara konsisten
  (misalnya mengubah `status_entries` dan `status_porcelain` sekaligus atau
  menghapus `baseline_load_issues`) tanpa memicu ketidakcocokan struktural.
- **Mengapa hash tanpa kunci bukan mitigasi:** Menambahkan digest SHA-256
  biasa di dalam `manifest.json` yang dapat ditulis oleh pihak yang sama
  tidak mencegah manipulasi lokal karena penyerang dapat menghitung ulang
  digest tersebut.
- **Desain tambahan yang diperlukan bila store tidak dipercaya:** Keaslian
  terhadap manipulasi lokal memerlukan otentikasi di luar jangkauan privilege
  worker — misalnya HMAC/tanda tangan asimetris dengan kunci rahasia di luar
  akses worker, store pada UID terpisah atau izin read-only setelah `create`,
  atau penyimpanan audit bertanda tangan append-only terpisah (terkait T005).
  Selama desain tersebut belum ada di luar scope T004, risiko manipulasi lokal
  atas `manifest.json` tetap menjadi **residual risk** yang terdokumentasi.

## 4. Life cycle

```text
create checkpoint  →  ubah file dalam scope  →  validate
                                              ├─ lulus        →  lanjut workflow
                                              └─ gagal        →  rollback otomatis
worker gagal                                   →  rollback otomatis
BLOCKED                                        →  blocked-check, lalu rollback
                                                 atau acknowledge eksplisit
```

## 5. Kontrak laporan

| Laporan | Isi minimum | Exit code |
|---|---|---|
| `manifest` | `checkpoint_id`, `task_id`, `created_at`, `store`, `repo_root`, `note`, `git`, `entries` | 0 |
| `verify` | `checkpoint_id`, `drifted`, `status` | 0 saat cocok, 5 saat drift |
| `restore` | `checkpoint_id`, `task_id`, `reason`, `status`, `restored`, `removed`, `unchanged`, `failed`, `failures`, `manual_intervention_required`, `notes` | 0 saat lengkap; 3 jika gagal/parsial |
| `validation` | `checkpoint_id`, `task_id`, `command`, `exit_code`, `status`, `restore` | 0 saat lulus, 1 saat rollback lengkap, 3 jika rollback gagal/parsial |
| `blocked` | `task_id`, `status`, `uncontrolled`, `checkpointed`, `clean`, `head_clean`, `acknowledgement`, `notes` | 0, atau 4 saat ada perubahan tak terkontrol |

Nilai `status` pada laporan restore hanya `restored`, `partial`, atau `failed`.
Tidak ada status yang berarti "rollback gagal tetapi dilaporkan sukses".
`head_clean` memuat path yang identik dengan HEAD; path kotor tidak pernah
masuk ke dalamnya.

## 6. Aturan rollback

| aturan | Alasan |
|---|---|
| Rollback hanya menulis path yang tercatat di manifest | `.agents/RULES.md` §Scope |
| Rollback menghapus path eksplisit berjenis `absent`; file baru lain hanya dapat dipurge pada root scope dengan opt-in **dan** hanya jika terverifikasi sebagai file baru untracked non-ignored non-sensitif non-bulk dengan baseline lengkap | Mencegah penghapusan file tracked di luar manifest, file staged, file ignored, atau path pra-checkpoint |
| File tracked di luar manifest, staged new file, file/direktori yang sudah untracked **atau ignored** saat checkpoint, serta file ignored baru tidak pernah dihapus oleh purge | Bukan untracked worker output yang aman dihapus; tetap dipertahankan dan dilaporkan sebagai `failed` bila merupakan perubahan pasca-checkpoint |
| File ignored yang sudah ada saat checkpoint tidak pernah dianggap perubahan worker | Baseline mencatat ignored files secara terklasifikasi |
| Perubahan isi terhadap pre-existing non-excluded ignored file terdeteksi dan dilaporkan, tetapi file tidak diubah atau dihapus (bahkan saat `allow_root_scope_purge=True`) | Worker mengubah isi file yang diabaikan Git |
| File sensitif (`.env`, `.env.*`, `*.pem`, `*.key`) — baik yang diabaikan Git maupun yang muncul di `git status` — tidak pernah dibaca, di-hash isinya, atau dicatat nama mentahnya di `manifest.json`, hasil `to_json()`, maupun laporan runtime; saat memuat atau menserialisasi manifest legacy/malformed, entri sensitif pada `status_entries`, `status_porcelain`, `ignored_porcelain`, dan `ignored_digests` disaring menjadi penanda buram tanpa membaca isi file. Direktori bulk ignored (`.venv`, `venv`, `node_modules`, `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `dist`) tidak pernah di-fingerprint rekursif | Mencegah kebocoran secret/nama file sensitif ke manifest, round-trip legacy, dan laporan runtime sambil tetap melindungi path dari purge |
| Semua query Git wajib (`rev-parse`, `branch`, `status -z --untracked-files=all`, `ls-files -z`, `diff --cached -z`) serta fingerprinting ignored-file bersifat fail-closed; exception selama klasifikasi purge di `restore_checkpoint()` ditangkap di boundary rollback | Mengembalikan `RollbackError` dengan `RestoreReport(status="failed", manual_intervention_required=true)`, nol penghapusan (`removed=()`), diagnostik tersanitasi tanpa membocorkan path sensitif, dan tidak pernah melaporkan sukses atau `partial` |
| Post-restore index verification: `git diff --cached --name-only -z` dijalankan untuk setiap entry checkpoint | Staged change di index masih ada setelah working tree dipulihkan |
| Direktori tidak pernah dihapus rekursif | Di luar scope eksplisit |
| Purge saat scope mencakup repository root ditolak tanpa opt-in eksplisit atau bila baseline bersifat legacy/tidak lengkap/tidak konsisten/malformed (termasuk `status_entries` terpotong, ketidakcocokan `status_entries` vs `status_porcelain`, kode status invalid, path menjadi kosong/tidak aman setelah normalisasi, `head` valid dengan `status_porcelain` kosong pada manifest legacy, atau path legacy berkutip/escape) | Mencegah penghapusan massal di luar scope atau berdasar baseline legacy/rusak dan selalu gagal-closed (`manual_intervention_required=true`) |
| File baru atau perubahan yang tidak dapat dipurge dengan aman (subdirectory, root tanpa opt-in, tracked/staged/ignored/protected, atau baseline legacy/ambigu) dilaporkan sebagai `failed`/`partial` dan memerlukan intervensi manual | Rollback tidak boleh mengklaim sukses saat perubahan tertinggal |
| Kegagalan per file tidak berhenti rollback; semuanya dicatat | Laporan jujur tentang apa yang berhasil |
| Restore manual tidak purge file baru kecuali diminta | Restore manual tidak menghapus pekerjaan yang tidak tercatat |

## 6.1 Deteksi perubahan worker

Rollback dan `verify` membandingkan state saat ini dengan baseline checkpoint
dalam satu klasifikasi terpisah (`ScopeChangeClassification`). Baseline modern
(`baseline_format == "porcelain-z-v1"`) mencatat:
- Semua path non-sensitif dari `git status --porcelain -z --untracked-files=all` ke `status_entries` (level file, lossless untuk spasi, tanda kutip, dan karakter khusus; juga menulis `status_porcelain` non-sensitif)
- Penanda jalur buram `(xy, sha256("protected-path:" + path))` di `protected_status_markers` untuk file sensitif (`.env`, `.env.*`, `*.pem`, `*.key`) yang muncul di `git status` (untracked/staged/modified) tanpa pernah membaca isinya atau menyimpan nama mentahnya di `manifest.json`
- Path ignored non-sensitif dari `git ls-files -z --others --ignored --exclude-standard --directory` dalam scope checkpoint (direktori bulk seperti `.venv/`, `venv/`, `node_modules/`, `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `dist/` dicatat pada level direktori saja dan tidak pernah dibaca/di-fingerprint secara rekursif)
- SHA256 hanya untuk pre-existing non-sensitive, non-bulk ignored regular file/symlink dalam scope (fail-closed jika tidak terbaca)
- Penanda jalur buram (`protected_ignored_markers`) untuk file ignored sensitif (`.env`, `.env.*`, `*.pem`, `*.key`) tanpa pernah membaca isi, menghitung hash isi, atau menyimpan nama file mentahnya di `manifest.json`

Batas manifest legacy dan keterbatasan proteksi nama sensitif:
- Manifest legacy (tanpa `baseline_format == "porcelain-z-v1"` atau tanpa daftar `status_entries` dan `status_porcelain` yang eksplisit serta konsisten) tidak dapat dibuktikan kelengkapannya karena `git status` lama bersifat fail-open dan dapat memakai kutipan/escape C-style; karenanya root-scope purge selalu ditolak (fail-closed) pada manifest legacy, manifest modern yang tidak konsisten/terpotong/malformed, dan path legacy berkutip/escape.
- Saat `load_checkpoint()` memuat manifest legacy/malformed maupun saat `Checkpoint.to_json()` menserialisasi ulang manifest, nama file sensitif pada `status_entries`, `status_porcelain`, `ignored_porcelain`, dan `ignored_digests` disaring keluar (termasuk digest legacy) dan dipetakan ke penanda jalur buram jika kode status dan path valid tanpa pernah membaca atau meng-hash isi file; `baseline_load_issues` (sudah disanitasi terhadap nama sensitif) ikut dipertahankan melalui `to_json()` dan `load_checkpoint()` sehingga kondisi fail-closed tidak hilang pada round-trip, sementara manifest valid legacy maupun modern pra-Round-7 tanpa field tersebut tetap kompatibel.
- Deteksi nama sensitif berbasis pola nama (`.env`, `.env.*`, `*.pem`, `*.key`); file rahasia dengan nama di luar pola tersebut tidak otomatis terklasifikasi sensitif. Selain itu, penanda jalur SHA-256 mencegah pencatatan nama mentah di `manifest.json`, hasil `to_json()`, dan laporan runtime (`RestoreReport.failed`, `BlockedReport.uncontrolled`, `verify` — yang memakai label buram `<redacted-sensitive:<hash12>>` untuk path sensitif yang baru atau tidak dapat dicocokkan secara aman), namun tanpa kunci eksternal penanda SHA-256 tetap dapat diuji secara offline terhadap kandidat nama umum oleh pihak yang memiliki akses baca ke store lokal.

Perubahan worker yang terdeteksi (dipisahkan kategori agar hanya `new_untracked` yang memenuhi syarat opt-in root purge):
- Untracked files baru (`??`, non-ignored, non-sensitive, non-bulk) — satu-satunya kategori yang boleh di-purge saat `allow_root_scope_purge=True` dengan baseline modern valid (`porcelain-z-v1`)
- Staged new files (`A `) — dipertahankan, dilaporkan `failed`
- Perubahan tracked di luar manifest (`M`, `D`, `R`, `C`, dll.) — dipertahankan, dilaporkan `failed`
- Ignored files baru (non-sensitif maupun sensitif) — dipertahankan, dilaporkan `failed`, path sensitif tidak pernah dibaca atau disebut nama mentahnya
- Pre-existing non-excluded ignored files yang isinya berubah — dipertahankan, dilaporkan `failed`
- Path dengan baseline legacy/tidak lengkap/ambigu atau path terproteksi yang tidak cocok — dipertahankan, dilaporkan `failed` (label buram `<redacted-sensitive:...>` untuk path sensitif)

File yang **dikecualikan** dari deteksi (bukan hasil worker):
- Path yang tercakup manifest checkpoint
- Path (dan isi direktori untracked pra-checkpoint) yang sudah ada di baseline (`status_entries`/`status_porcelain` atau `ignored_porcelain`)
- Pre-existing protected sensitive files (baik ignored maupun di `git status` seperti `A `, ` M`, `??`) yang cocok dengan kebijakan penanda terpadu pada baseline valid (`_is_preexisting_protected_status_path`)
- Pre-existing bulk ignored directories dan seluruh isinya
- Pre-existing non-excluded ignored files yang isinya sama dengan checkpoint (digest cocok)

## 6.2 Post-restore index verification

Setelah working tree dipulihkan, rollback memeriksa apakah Git index
masih berisi perubahan yang tidak sesuai checkpoint. Perintah
`git diff --cached --name-only -z` dijalankan untuk setiap entry checkpoint.
Jika index masih berisi perubahan, path dilaporkan ke `failed` dengan
catatan "staged change remains in Git index after restore". Ini
mencegah rollback melaporkan `restored` sementara `git status`
masih menunjukkan perubahan di index.

## 7. Kegagalan rollback tidak disembunyikan

Ini adalah ketentuan paling penting dari T004:

1. Setiap file yang gagal dipulihkan masuk ke `failed` dan `failures`.
2. Status `partial` berarti sebagian berhasil (hanya bila tidak ada error
   klasifikasi state repository atau `baseline_load_issues`); status `failed`
   berarti pemulihan gagal atau kondisi kerja tidak dapat diverifikasi dengan
   aman (termasuk ketika query Git, discovery ignored-file, atau fingerprinting
   ignored-file gagal selama klasifikasi purge, atau saat
   `baseline_load_issues` non-kosong).
3. `manual_intervention_required` bernilai `true` pada kedua kasus.
4. Perkakas melempar `RollbackError`; tidak ada jalur di mana exception itu
   ditelan.
5. CLI mencetak laporan JSON ke `stderr` dan keluar dengan exit code `3` yang
   berbeda dari exit code rollback Biasa, disertai kalimat
   "rollback did not complete; manual intervention is required".
6. Kegagalan verifikasi setelah tulis diperlakukan sebagai kegagalan, bukan
   sebagai restore yang berhasil diam-diam.

## 8. Status BLOCKED

`.agents/WORKFLOW.md` §2 mensyaratkan alasan saat task masuk `BLOCKED`, tetapi
tidak mengatur apa yang terjadi pada working tree. `blocked-check` menutup celah
itu tanpa menambah approval gate:

| Status laporan | Arti |
|---|---|
| `clear` | Semua path scope tercakup checkpoint atau identik dengan HEAD |
| `uncontrolled-changes` | Ada path scope yang berbeda dari checkpoint dan dari HEAD |
| `acknowledged` | Perubahan tidak terkontrol sengaja dibiarkan dan dicatat tertulis |

`blocked-check` fail-closed atas **seluruh** direktori cakupan
checkpoint, bukan hanya path yang disebut pemanggil: setiap
perubahan belum dikomit (file tracked yang berubah atau dihapus,
maupun file untracked baru) di dalam direktori cakupan checkpoint
yang tidak tercakup checkpoint dilaporkan `uncontrolled-changes`
dan exit code `4`, walaupun pemanggil hanya menyebut path yang
sudah di-checkpoint. Bila query Git (`ls-files -z` atau
`status --porcelain -z`) gagal, `blocked-check` melempar
`CheckpointError` dan tidak pernah melaporkan `clear`. File dan isi
direktori yang sudah untracked sejak checkpoint dibuat, serta path
sensitif pra-checkpoint (`A `, ` M`, `??`, dll.) yang cocok dengan
kebijakan penanda terpadu pada baseline valid, bukan hasil worker dan
tidak dilaporkan; sebaliknya path sensitif baru atau yang tidak dapat
dicocokkan secara aman gagal-closed ke `uncontrolled-changes` dengan
label buram `<redacted-sensitive:<hash12>>` tanpa membuka nama mentahnya.
Ini menjaga janji kontrak: workspace tidak pernah dilaporkan aman
selama masih ada perubahan dalam cakupan yang tidak dapat diverifikasi.

`acknowledged` **bukan** PASS. Laporan memuat catatan yang
menyatakannya, dan `git status` tetap menunjukkan perubahan
tersebut. Yang membuat acknowledge layak adalah tertulisnya
alasan pada file task, bukan flag di CLI.

## 9. Batas T004

T004 **tidak**:

- menambah persistence audit entri task otomatis; itu T005
  (`docs/orchestration/audit-trail.md` §6);
- mengaktifkan autonomous multi-task loop; `.agents/WORKFLOW.md` §9 tetap
  berlaku;
- membuat approval gate baru, tidak menyentuh `.agents/AGENTS.md`,
  `.agents/RULES.md`, atau `.agents/WORKFLOW.md`;
- mengubah workflow CI, konfigurasi deployment, manifest dependency, atau
  production code;
- mengintegrasikan verify ke `.github/workflows/ci.yml`; itu kategori `CI` dan
  memerlukan approval manusia tertulis;
- mengotomasi bootstrap worker atau task locking; itu pekerjaan terpisah pada
  `tasks/active/T003-multi-agent-orchestration.md` Follow-up butir 1 dan 2.

## 10. Pemakaian

```bash
# sebelum perubahan berisiko, pada canonical workspace
python3 scripts/task_checkpoint.py create --task T004 \
  --path docs/orchestration/checkpoint-and-rollback.md \
  --path scripts/task_checkpoint.py

# menjalankan validasi; exit non-zero memicu rollback otomatis
python3 scripts/task_checkpoint.py run-validation --id CP-T004-001 -- \
  python3 tests/governance/test_task_checkpoint.py

# worker gagal
python3 scripts/task_checkpoint.py rollback --id CP-T004-001 \
  --cause worker-failure --detail "worker exited 1"

# sebelum menutup task sebagai BLOCKED
python3 scripts/task_checkpoint.py blocked-check --task T004 \
  --path scripts/task_checkpoint.py
```

## 11. Pemisahan identitas T004

`tasks/TODO.md` dan `.agents/WORKFLOW.md` §9 menetapkan T004 sebagai
checkpoint/rollback. PR #108 memakai ID `T004` untuk Agent Task Orchestrator
Runtime, yaitu pekerjaan berbeda yang belum direview dan CI Frontend-nya gagal;
PR itu bukan penyelesaian T004 checkpoint/rollback. Renumbering atau penamaan
resmi adalah keputusan manusia (`.agents/AGENTS.md` §7 butir 7) dan tidak
dikerjakan pada T004.