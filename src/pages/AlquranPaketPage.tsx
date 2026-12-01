import { useCallback, useEffect, useMemo, useState } from "react";
import PemilihTahunBulan, { type BulanData } from "../components/PemilihTahunBulan";
import { labelBulan } from "../lib/bulan";
import PemilihHalaqah, {
  ambilGuru,
  ambilPengampu,
  halaqahDiampu,
  type HalaqahData,
} from "../components/PemilihHalaqah";
import DropdownCari from "../components/DropdownCari";
import FormTargetPaket from "../components/FormTargetPaket";
import DialogAksiPaket, { type JenisAksiPaket } from "../components/DialogAksiPaket";
import DialogRiwayatSantri from "../components/DialogRiwayatSantri";
import TabelTargetPaket from "../components/TabelTargetPaket";
import KotakBelumLengkap from "../components/KotakBelumLengkap";
import {
  adalahAksesPenuh,
  bolehSetujuiTarget,
  hanyaHalaqahDiampu,
} from "../lib/roles";
import { useAuth } from "../lib/auth-context";
import { supabase } from "../lib/supabase";
import {
  batalkanPaket,
  infoKonfirmasi,
  setujuiPaket,
  setujuiSemuaAlquranHalaqah,
  tolakPaket,
  type MatriksPaket,
} from "../lib/target";

const STATUS_OPSI = [
  { nilai: "", label: "Semua status" },
  { nilai: "Menunggu", label: "Menunggu" },
  { nilai: "Disetujui", label: "Disetujui" },
  { nilai: "Belum ada target", label: "Belum ada target" },
];

/**
 * Target Al Qur'an T7d [2/2]: SATU BARIS per santri (tiga bidang = satu paket).
 *
 * Baca lewat RPC `target_paket_matriks(halaqah, bulan)` — satu panggilan per halaqah,
 * tanpa memuat seluruh santri. Tulis lewat RPC paket (`ajukan_target_paket`,
 * `setujui_paket`, `tolak_paket`, `batalkan_paket`, `ajukan_target_massal_alquran_paket`,
 * `setujui_semua_alquran_halaqah`). Aturan bisnis tetap di database; berkas ini hanya
 * menampilkan dan memanggil.
 */
export default function AlquranPaketPage() {
  const { profile } = useAuth();
  const aksesPenuh = !!profile && adalahAksesPenuh(profile.role);
  const bolehSetujui = !!profile && bolehSetujuiTarget(profile.role, "alquran");
  const batasiAmanah = !!profile && hanyaHalaqahDiampu(profile.role);

  const [memuatAwal, setMemuatAwal] = useState(true);
  const [galat, setGalat] = useState<string | null>(null);
  const [pesan, setPesan] = useState<string | null>(null);

  const [halaqahList, setHalaqahList] = useState<HalaqahData[]>([]);
  const [pengampu, setPengampu] = useState<Record<string, string>>({});
  const [bulanList, setBulanList] = useState<BulanData[]>([]);
  const [tahun, setTahun] = useState<number | "">("");
  const [bulanId, setBulanId] = useState("");
  const [halaqahId, setHalaqahId] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const [baris, setBaris] = useState<MatriksPaket[]>([]);
  const [memuat, setMemuat] = useState(false);
  const [muatUlangKe, setMuatUlangKe] = useState(0);

  const [form, setForm] = useState<null | { mode: "ajukan" | "ubah" | "massal"; baris?: MatriksPaket }>(null);
  const [riwayat, setRiwayat] = useState<null | { baris: MatriksPaket }>(null);
  const [aksi, setAksi] = useState<null | { jenis: JenisAksiPaket; baris: MatriksPaket; perluKonfirmasi: boolean; lewat: boolean }>(null);
  const [sedang, setSedang] = useState(false);

  const bulanPeta = useMemo(() => new Map(bulanList.map((b) => [b.id, b])), [bulanList]);
  const bulanTerpilih = bulanPeta.get(bulanId);
  const labelBulanTerpilih = bulanTerpilih ? labelBulan(bulanTerpilih) : "";

  // ---- Muat daftar pilihan (halaqah, bulan, pengampu) ----
  useEffect(() => {
    if (!profile) return;
    let aktif = true;
    setMemuatAwal(true);
    setGalat(null);
    void (async () => {
      try {
        const [h, b, guru] = await Promise.all([
          supabase
            .from("halaqahs")
            .select("id, code, name")
            .eq("domain", "alquran")
            .eq("is_active", true)
            .order("code"),
          supabase
            .from("hijri_months")
            .select("id, month_no, name, academic_years!inner(hijri_year)")
            .order("month_no"),
          ambilGuru(),
        ]);
        if (!aktif) return;
        const pesanGalat = h.error?.message ?? b.error?.message;
        if (pesanGalat) throw new Error(pesanGalat);
        const petaGuru = await ambilPengampu();
        if (!aktif) return;
        setPengampu(petaGuru);
        const daftarHalaqah = (h.data ?? []) as HalaqahData[];
        const ampu = batasiAmanah ? halaqahDiampu(guru, profile.id) : null;
        const tersaring = daftarHalaqah.filter((x) => !ampu || ampu.has(x.id));
        setHalaqahList(tersaring);
        setHalaqahId((prev) => prev || (batasiAmanah ? tersaring[0]?.id ?? "" : tersaring[0]?.id ?? ""));

        const semuaBulan = ((b.data ?? []) as unknown as Array<{
          id: string;
          month_no: number;
          name: string;
          academic_years: { hijri_year: number } | { hijri_year: number }[];
        }>).map((m) => {
          const ay = Array.isArray(m.academic_years) ? m.academic_years[0] : m.academic_years;
          return { id: m.id, month_no: m.month_no, name: m.name, hijri_year: ay?.hijri_year ?? 0 };
        });
        semuaBulan.sort((a, c) => a.hijri_year - c.hijri_year || a.month_no - c.month_no);
        setBulanList(semuaBulan);
        const tahunTerakhir = semuaBulan[semuaBulan.length - 1]?.hijri_year ?? "";
        setTahun((prev) => (prev !== "" ? prev : tahunTerakhir));
        // Bulan default: bulan berjalan dari database.
        try {
          const { data: berjalan } = await supabase.rpc("target_bulan_berjalan", { p_domain: "alquran" });
          const id = (berjalan as unknown as string) ?? "";
          if (aktif && id) setBulanId(id);
        } catch {
          /* biarkan kosong; pengguna bisa memilih manual */
        }
      } catch (e: unknown) {
        if (aktif) setGalat(`Gagal memuat pilihan: ${e instanceof Error ? e.message : String(e)}`);
      } finally {
        if (aktif) setMemuatAwal(false);
      }
    })();
    return () => {
      aktif = false;
    };
  }, [profile, batasiAmanah]);

  // ---- Muat matriks target: SATU panggilan RPC per halaqah x bulan ----
  const muatMatriks = useCallback(async () => {
    if (!halaqahId || !bulanId) {
      setBaris([]);
      return;
    }
    setMemuat(true);
    setGalat(null);
    try {
      const hasil = await supabase.rpc("target_paket_matriks", {
        p_halaqah_id: halaqahId,
        p_effective_month_id: bulanId,
      });
      if (hasil.error) throw new Error(hasil.error.message);
      setBaris(((hasil.data as unknown as MatriksPaket[]) ?? []) ?? []);
    } catch (e: unknown) {
      setGalat(`Gagal memuat target: ${e instanceof Error ? e.message : String(e)}`);
      setBaris([]);
    } finally {
      setMemuat(false);
    }
  }, [halaqahId, bulanId]);

  useEffect(() => {
    if (memuatAwal) return;
    void muatMatriks();
  }, [memuatAwal, muatMatriks, muatUlangKe]);

  async function muatUlang() {
    setMuatUlangKe((k) => k + 1);
  }

  const barisTampil = useMemo(() => {
    if (!statusFilter) return baris;
    return baris.filter((b) => b.status === statusFilter);
  }, [baris, statusFilter]);

  const jumlahMenunggu = useMemo(() => baris.filter((b) => b.status === "Menunggu").length, [baris]);

  function gantiTahun(t: number) {
    setTahun(t);
    if (bulanId && !bulanList.some((b) => b.id === bulanId && Number(b.hijri_year) === t)) {
      setBulanId("");
    }
  }

  function labelSantri(b: MatriksPaket): string {
    const kode = halaqahList.find((h) => h.id === halaqahId)?.code ?? "";
    return kode ? `${b.nama} (${kode})` : b.nama;
  }

  // ---- Aksi per paket (setujui / tolak / batalkan) ----
  async function bukaAksi(jenis: JenisAksiPaket, barisSatu: MatriksPaket) {
    setPesan(null);
    let perluKonfirmasi = false;
    let lewat = false;
    if (bulanId) {
      try {
        const info = await infoKonfirmasi("alquran", bulanId);
        perluKonfirmasi = !!info?.perlu_konfirmasi;
        lewat = !!info?.lewat;
      } catch {
        /* database menolak bila perlu */
      }
    }
    setAksi({ jenis, baris: barisSatu, perluKonfirmasi, lewat });
  }

  async function jalankanAksi(opsi: { alasan: string; konfirmasi: boolean }) {
    if (!aksi) return;
    setSedang(true);
    setPesan(null);
    try {
      const pid = aksi.baris.pengajuan_id;
      if (aksi.jenis === "setujui") {
        await setujuiPaket(pid!, opsi.konfirmasi);
        setPesan("Paket target disetujui dan dipakai laporan pada bulan berlakunya.");
      } else if (aksi.jenis === "tolak") {
        await tolakPaket(pid!, opsi.alasan, opsi.konfirmasi);
        setPesan("Paket target ditolak. Alasan tersimpan dan tampil ke pengaju; target tetap ada di riwayat.");
      } else {
        await batalkanPaket(pid!);
        setPesan("Pengajuan paket dibatalkan (target tetap tersimpan sebagai riwayat).");
      }
      setAksi(null);
      await muatUlang();
    } catch (e) {
      setPesan(`Gagal: ${e instanceof Error ? e.message : String(e)}`);
    } finally {
      setSedang(false);
    }
  }

  /** Bulk "Setujui semua target halaqah ini" (Masul Al Quran/Mudir/Admin). */
  async function setujuiSemua() {
    if (!halaqahId) return;
    setPesan(null);
    try {
      const info = bulanId ? await infoKonfirmasi("alquran", bulanId) : null;
      if (info?.perlu_konfirmasi) {
        if (!aksesPenuh) {
          setPesan("Gagal: bulan sudah lewat/terkunci. Hanya Mudir atau Admin yang dapat menyetujui.");
          return;
        }
        const lanjut = window.confirm(
          `${info.lewat ? "Bulan sudah lewat" : "Bulan sudah dikunci"}. Tetap setujui semua target halaqah ini?`,
        );
        if (!lanjut) return;
      }
      setSedang(true);
      const h = await setujuiSemuaAlquranHalaqah({ halaqahId, bulanId: bulanId || null, konfirmasi: !!info?.perlu_konfirmasi });
      setPesan(`${h.jumlah_paket ?? 0} paket target disetujui${labelBulanTerpilih ? ` untuk ${labelBulanTerpilih}` : ""}.`);
      await muatUlang();
    } catch (e) {
      setPesan(`Gagal: ${e instanceof Error ? e.message : String(e)}`);
    } finally {
      setSedang(false);
    }
  }

  return (
    <div className="space-y-4">
      {/* T7e: kotak "data belum lengkap" di paling atas konten, setelah submenu+judul. */}
      <KotakBelumLengkap domain="alquran" />

      <div className="rounded-xl bg-white p-4 ring-1 ring-black/5">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <PemilihHalaqah
            id="target-alquran-filter-halaqah"
            label="Halaqah"
            halaqah={halaqahList}
            pengampu={pengampu}
            nilai={halaqahId}
            onChange={setHalaqahId}
            opsiKosong={batasiAmanah ? undefined : "Semua halaqah"}
            keterangan={
              batasiAmanah
                ? "Hanya halaqah yang Anda ampu."
                : pengampu[halaqahId]
                  ? `Musyrif/ah: ${pengampu[halaqahId]}`
                  : undefined
            }
          />
          <PemilihTahunBulan
            bulan={bulanList}
            tahun={tahun}
            bulanId={bulanId}
            idAwalan="target-alquran-filter-bulan"
            onTahun={gantiTahun}
            onBulan={setBulanId}
            tanpaDataAwal
            domain="alquran"
            catatan="Bulan berlaku target."
          />
          <DropdownCari
            id="target-alquran-filter-status"
            label="Status"
            opsi={STATUS_OPSI}
            nilai={statusFilter}
            onChange={setStatusFilter}
            opsiKosong="Semua status"
            placeholderCari="Ketik status..."
          />
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-black/5 pt-3">
          <button
            type="button"
            onClick={() => {
              setPesan(null);
              setForm({ mode: "ajukan" });
            }}
            className="rounded-lg bg-kusafa px-3 py-2 text-sm font-medium text-white hover:bg-kusafa/90"
          >
            Ajukan target santri
          </button>
          <button
            type="button"
            onClick={() => {
              setPesan(null);
              setForm({ mode: "massal" });
            }}
            disabled={!halaqahId}
            className="rounded-lg border border-kusafa bg-white px-3 py-2 text-sm font-medium text-kusafa hover:bg-kusafa-light disabled:opacity-50"
          >
            Isi massal halaqah
          </button>
          <p className="text-xs text-gray-600">
            {bolehSetujui
              ? "Anda boleh menyetujui/menolak paket target."
              : "Pengampu mengajukan paket; persetujuan oleh Masul Al Quran, Mudir, atau Admin."}
          </p>
        </div>
      </div>

      {galat && (
        <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-800">
          {galat}
        </p>
      )}
      {pesan && (
        <p role="status" className="rounded-lg bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
          {pesan}
        </p>
      )}

      <div className="rounded-xl bg-white ring-1 ring-black/5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-black/5 px-4 py-3">
          <h2 className="text-base font-bold text-gray-900">Target Al Qur'an per santri</h2>
          <p className="text-xs text-gray-600">
            {memuat
              ? "memuat..."
              : `${barisTampil.length} santri`}
            {jumlahMenunggu > 0 ? ` · ${jumlahMenunggu} paket menunggu persetujuan` : ""}
            {labelBulanTerpilih ? ` · bulan berlaku ${labelBulanTerpilih}` : ""}
          </p>
        </div>
        {memuatAwal ? (
          <p className="px-4 py-8 text-center text-sm text-gray-600">Memuat...</p>
        ) : !halaqahId ? (
          <p className="px-4 py-8 text-center text-sm text-gray-600">
            Pilih halaqah untuk melihat target santri.
          </p>
        ) : !bulanId ? (
          <p className="px-4 py-8 text-center text-sm text-gray-600">Pilih bulan berlaku target.</p>
        ) : (
          <TabelTargetPaket
            baris={barisTampil}
            halaqahKode={halaqahList.find((h) => h.id === halaqahId)?.code ?? ""}
            pengampu={pengampu[halaqahId] ?? ""}
            bolehSetujui={bolehSetujui}
            profileId={profile?.id ?? null}
            sedang={sedang}
            onSetujuiSemua={() => void setujuiSemua()}
            onAksi={(jenis, b) => void bukaAksi(jenis, b)}
            onUbah={(b) => {
              setPesan(null);
              setForm({ mode: "ubah", baris: b });
            }}
            onRiwayat={(b) => setRiwayat({ baris: b })}
          />
        )}
      </div>

      <div className="rounded-lg bg-white px-4 py-3 text-xs text-gray-700 ring-1 ring-black/5">
        <p>
          Satu baris = satu paket tiga bidang (Tilawah, Tahfidz, Kitabah). Angka adalah target{" "}
          <strong>harian</strong>; target bulanan = target harian × Hadir. Sel <strong>–</strong> berarti
          belum ada target pada bidang itu. Nilai <strong>menunggu</strong> tampil sebagai
          "berlaku → menunggu"; bila Anda berhak menyetujui, setujui paketnya untuk mengganti nilai berlaku.
        </p>
      </div>

      {form && (
        <FormTargetPaket
          mode={form.mode}
          baris={form.baris ?? null}
          halaqah={halaqahList}
          pengampu={pengampu}
          bulan={bulanList}
          halaqahAwal={halaqahId}
          bulanAwal={bulanId}
          tahunAwal={tahun}
          aksesPenuh={aksesPenuh}
          sedang={sedang}
          onSedang={setSedang}
          onBatal={() => setForm(null)}
          onSelesai={async (p) => {
            setForm(null);
            setPesan(p);
            await muatUlang();
          }}
          onMassalSelesai={async (p) => {
            setForm(null);
            setPesan(p);
            await muatUlang();
          }}
        />
      )}

      {riwayat && (
        <DialogRiwayatSantri baris={riwayat.baris} onTutup={() => setRiwayat(null)} />
      )}

      {aksi && (
        <DialogAksiPaket
          aksi={aksi.jenis}
          ringkasan={`${labelSantri(aksi.baris)} · paket Tilawah/Tahfidz/Kitabah${labelBulanTerpilih ? ` · mulai ${labelBulanTerpilih}` : ""}`}
          perluKonfirmasi={aksi.perluKonfirmasi}
          lewat={aksi.lewat}
          aksesPenuh={aksesPenuh}
          sedang={sedang}
          onBatal={() => setAksi(null)}
          onJalankan={(opsi) => void jalankanAksi(opsi)}
        />
      )}
    </div>
  );
}
