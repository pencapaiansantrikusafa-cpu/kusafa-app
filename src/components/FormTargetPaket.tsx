import { useEffect, useMemo, useState } from "react";
import DropdownCari from "./DropdownCari";
import PemilihTahunBulan, { type BulanData } from "./PemilihTahunBulan";
import { supabase } from "../lib/supabase";
import {
  ajukanMassalPaketAlquran,
  ajukanTargetPaket,
  infoKonfirmasi,
  type MatriksPaket,
} from "../lib/target";

/** Bidang paket yang bisa diisi. Kosong = tidak berubah (bukan nol). */
type BidangKode = "tilawah" | "tahfidz" | "kitabah";

const LABEL_BIDANG: Record<BidangKode, string> = {
  tilawah: "Tilawah (halaman/hari)",
  tahfidz: "Tahfidz (baris/hari)",
  kitabah: "Kitabah (halaman/hari)",
};

const PLACEHOLDER: Record<BidangKode, string> = {
  tilawah: "mis. 2",
  tahfidz: "mis. 10",
  kitabah: "mis. 1",
};

interface Props {
  mode: "ajukan" | "ubah" | "massal";
  /** Baris matriks yang diubah (mode ubah). */
  baris?: MatriksPaket | null;
  halaqah: { id: string; code: string; name: string }[];
  pengampu: Record<string, string>;
  bulan: BulanData[];
  halaqahAwal?: string;
  bulanAwal?: string;
  tahunAwal?: number | "";
  aksesPenuh: boolean;
  sedang: boolean;
  onSedang: (v: boolean) => void;
  onBatal: () => void;
  onSelesai: (pesan: string) => void;
  onMassalSelesai: (pesan: string) => void;
}

/**
 * Form paket target Al Qur'an (T7d [2/2]): tiga isian angka + bulan berlaku.
 * Kosong berarti TIDAK BERUBAH (bukan nol), jadi paket sebagian sah: hanya bidang
 * yang diisi yang menjadi baris baru. Mode `massal` mengisi satu halaqah sekaligus
 * dengan pilihan mengecualikan santri; penyesuaian per santri tetap lewat mode `ubah`.
 *
 * Bulan lewat/terkunci hanya Mudir/Admin dan wajib centang konfirmasi eksplisit
 * (RPC menolak yang lain). Angka negatif ditolak jelas di form; angka 0 ditolak
 * database (target nol tidak bermakna) sehingga tetap ditampilkan pesannya.
 */
export default function FormTargetPaket({
  mode,
  baris,
  halaqah,
  bulan,
  halaqahAwal,
  bulanAwal,
  tahunAwal,
  aksesPenuh,
  sedang,
  onSedang,
  onBatal,
  onSelesai,
  onMassalSelesai,
}: Props) {
  const massal = mode === "massal";
  const ubah = mode === "ubah" && !!baris;

  const [halaqahId, setHalaqahId] = useState(halaqahAwal ?? halaqah[0]?.id ?? "");
  const [santriId, setSantriId] = useState("");
  const [nilai, setNilai] = useState<Record<BidangKode, string>>({ tilawah: "", tahfidz: "", kitabah: "" });
  const [tahun, setTahun] = useState<number | "">(tahunAwal ?? "");
  const [bulanId, setBulanId] = useState(bulanAwal ?? "");
  const [galat, setGalat] = useState<string | null>(null);
  const [peringatan, setPeringatan] = useState<string | null>(null);
  const [konfirmasi, setKonfirmasi] = useState(false);

  const [anggota, setAnggota] = useState<Array<{ id: string; nama: string }>>([]);
  const [keluarkan, setKeluarkan] = useState<Set<string>>(new Set());
  const [memuatAnggota, setMemuatAnggota] = useState(false);

  // Mode ubah: nilai awal = nilai berlaku paket santri itu.
  useEffect(() => {
    if (!ubah || !baris) return;
    setNilai({
      tilawah: baris.tilawah === null ? "" : String(baris.tilawah),
      tahfidz: baris.tahfidz === null ? "" : String(baris.tahfidz),
      kitabah: baris.kitabah === null ? "" : String(baris.kitabah),
    });
  }, [ubah, baris]);

  // Mode ubah/massal: daftar anggota halaqah untuk dipilih/dikecualikan.
  useEffect(() => {
    if (!halaqahId) {
      setAnggota([]);
      return;
    }
    let aktif = true;
    setMemuatAnggota(true);
    void (async () => {
      const { data } = await supabase
        .from("halaqah_members")
        .select("student_id, students!inner(full_name)")
        .eq("halaqah_id", halaqahId)
        .is("left_on", null);
      if (!aktif) return;
      const daftar = ((data ?? []) as unknown as Array<{
        student_id: string;
        students: { full_name: string } | { full_name: string }[];
      }>).map((r) => {
        const s = Array.isArray(r.students) ? r.students[0] : r.students;
        return { id: r.student_id, nama: s?.full_name ?? "" };
      });
      daftar.sort((a, b) => a.nama.localeCompare(b.nama));
      setAnggota(daftar);
      setMemuatAnggota(false);
    })();
    return () => {
      aktif = false;
    };
  }, [halaqahId]);

  /** Periksa bulan lewat/terkunci (RPC baca) setiap kali bulan berubah. */
  useEffect(() => {
    let aktif = true;
    setPeringatan(null);
    setKonfirmasi(false);
    if (!bulanId) return;
    void (async () => {
      try {
        const info = await infoKonfirmasi("alquran", bulanId);
        if (!aktif || !info) return;
        if (info.perlu_konfirmasi) {
          setPeringatan(
            info.lewat
              ? "Bulan berlaku yang dipilih SUDAH LEWAT. Mengubah target bulan lewat hanya untuk koreksi."
              : "Bulan berlaku yang dipilih SUDAH DIKUNCI.",
          );
        }
      } catch {
        if (aktif) setPeringatan(null);
      }
    })();
    return () => {
      aktif = false;
    };
  }, [bulanId]);

  const angkaValid = useMemo(() => {
    for (const k of ["tilawah", "tahfidz", "kitabah"] as BidangKode[]) {
      const teks = nilai[k].trim();
      if (teks === "") continue;
      const n = Number(teks.replace(",", "."));
      if (!Number.isFinite(n) || n < 0) return false;
    }
    return true;
  }, [nilai]);

  const adaIsi = useMemo(
    () => (["tilawah", "tahfidz", "kitabah"] as BidangKode[]).some((k) => nilai[k].trim() !== ""),
    [nilai],
  );

  const bisaSimpan = useMemo(() => {
    if (!bulanId) return false;
    if (!massal && !ubah && !santriId) return false;
    if (!massal && !halaqahId) return false;
    if (!adaIsi) return false;
    if (!angkaValid) return false;
    if (peringatan && !aksesPenuh) return false;
    if (peringatan && aksesPenuh && !konfirmasi) return false;
    return true;
  }, [bulanId, massal, ubah, santriId, halaqahId, adaIsi, angkaValid, peringatan, aksesPenuh, konfirmasi]);

  function angkaAtauNull(k: BidangKode): number | null {
    const teks = nilai[k].trim();
    if (teks === "") return null;
    return Number(teks.replace(",", "."));
  }

  async function simpan() {
    setGalat(null);
    const angkaAll: Record<BidangKode, number | null> = {
      tilawah: angkaAtauNull("tilawah"),
      tahfidz: angkaAtauNull("tahfidz"),
      kitabah: angkaAtauNull("kitabah"),
    };
    if (Object.values(angkaAll).some((n) => n !== null && n < 0)) {
      setGalat("Angka negatif tidak boleh. Isi angka 0 atau lebih (kosong = tidak berubah).");
      return;
    }
    if (Object.values(angkaAll).every((n) => n === null)) {
      setGalat("Isi minimal satu bidang: Tilawah, Tahfidz, atau Kitabah.");
      return;
    }
    const perluKonfirmasi = !!peringatan && aksesPenuh && konfirmasi;
    onSedang(true);
    try {
      if (massal) {
        const h = await ajukanMassalPaketAlquran({
          halaqahId,
          bulanId,
          tilawah: angkaAll.tilawah,
          tahfidz: angkaAll.tahfidz,
          kitabah: angkaAll.kitabah,
          keluarkan: [...keluarkan],
          konfirmasi: perluKonfirmasi,
        });
        onMassalSelesai(
          h.status === "disetujui"
            ? `Paket massal disetujui untuk ${h.jumlah_santri ?? 0} santri (berlaku mulai bulan terpilih).`
            : `Paket massal diajukan untuk ${h.jumlah_santri ?? 0} santri dan menunggu persetujuan.`,
        );
      } else {
        const studentId = ubah ? baris!.student_id : santriId;
        const h = await ajukanTargetPaket({
          studentId,
          bulanId,
          tilawah: angkaAll.tilawah,
          tahfidz: angkaAll.tahfidz,
          kitabah: angkaAll.kitabah,
          konfirmasi: perluKonfirmasi,
        });
        onSelesai(
          h.status === "disetujui"
            ? "Paket target tersimpan dan langsung disetujui (berlaku mulai bulan terpilih)."
            : "Paket target diajukan dan menunggu persetujuan Masul Al Quran / Mudir / Admin.",
        );
      }
    } catch (e) {
      setGalat(e instanceof Error ? e.message : String(e));
    } finally {
      onSedang(false);
    }
  }

  const judul =
    mode === "massal" ? "Isi massal paket target halaqah" : ubah ? "Ubah paket target santri" : "Ajukan paket target santri";

  return (
    <div className="fixed inset-0 z-50 flex items-end bg-black/40 sm:items-center sm:justify-center" role="presentation">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="judul-form-paket"
        className="max-h-[90vh] w-full overflow-y-auto rounded-t-2xl bg-white p-4 shadow-xl sm:max-w-xl sm:rounded-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 id="judul-form-paket" className="text-base font-bold text-gray-900">
          {judul}
        </h2>
        <p className="mt-1 text-xs text-gray-600">
          Satu paket berisi Tilawah, Tahfidz, dan Kitabah. <strong>Kosong = tidak berubah</strong> (bukan nol);
          isi satu atau lebih bidang. Angka adalah target <strong>harian</strong>.
        </p>

        <div className="mt-4 space-y-3">
          {ubah && baris ? (
            <div className="rounded-lg bg-gray-50 p-3 text-sm text-gray-700">
              <p>
                <span className="text-gray-500">Santri: </span>
                <strong className="text-gray-900">{baris.nama}</strong>
              </p>
              <p className="mt-0.5 text-xs text-gray-500">
                Mengubah paket membuat baris baru; target lama tetap utuh di riwayat.
              </p>
            </div>
          ) : (
            <>
              {!massal && (
                <div>
                  <label htmlFor="paket-halaqah" className="block text-sm font-medium text-gray-800">
                    Halaqah
                  </label>
                  <div className="mt-1">
                    <DropdownCari
                      id="paket-halaqah"
                      label="Halaqah"
                      opsi={halaqah.map((h) => ({ nilai: h.id, label: h.code }))}
                      nilai={halaqahId}
                      onChange={(id) => {
                        setHalaqahId(id);
                        setSantriId("");
                      }}
                      placeholderCari="Ketik kode halaqah..."
                    />
                  </div>
                </div>
              )}
              {!massal && (
                <DropdownCari
                  id="paket-santri"
                  label="Santri"
                  opsi={anggota.map((s) => ({ nilai: s.id, label: s.nama }))}
                  nilai={santriId}
                  onChange={setSantriId}
                  opsiKosong={memuatAnggota ? "Memuat santri..." : "— pilih santri —"}
                  placeholderCari="Ketik nama santri..."
                />
              )}
              {massal && (
                <div className="rounded-lg bg-gray-50 p-3">
                  <p className="text-sm font-medium text-gray-800">
                    Halaqah {halaqah.find((h) => h.id === halaqahId)?.code ?? "—"}
                  </p>
                  <p className="mt-0.5 text-xs text-gray-600">
                    Nilai yang diisi berlaku untuk SEMUA anggota. Centang santri yang ingin dikecualikan.
                  </p>
                  {memuatAnggota ? (
                    <p className="mt-2 text-xs text-gray-600">Memuat santri...</p>
                  ) : (
                    <ul className="mt-2 max-h-40 space-y-1 overflow-y-auto">
                      {anggota.map((s) => (
                        <li key={s.id}>
                          <label className="flex items-center gap-2 text-xs text-gray-700">
                            <input
                              type="checkbox"
                              checked={keluarkan.has(s.id)}
                              onChange={(e) => {
                                setKeluarkan((prev) => {
                                  const next = new Set(prev);
                                  if (e.target.checked) next.add(s.id);
                                  else next.delete(s.id);
                                  return next;
                                });
                              }}
                            />
                            <span>{s.nama}</span>
                          </label>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </>
          )}

          <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
            {(["tilawah", "tahfidz", "kitabah"] as BidangKode[]).map((k) => (
              <div key={k}>
                <label htmlFor={`paket-nilai-${k}`} className="block text-xs font-medium text-gray-800">
                  {LABEL_BIDANG[k]}
                </label>
                <input
                  id={`paket-nilai-${k}`}
                  type="number"
                  min="0"
                  step="0.1"
                  inputMode="decimal"
                  value={nilai[k]}
                  onChange={(e) => setNilai((prev) => ({ ...prev, [k]: e.target.value }))}
                  className="mt-1 w-full rounded-lg border border-gray-300 px-2 py-2 text-sm"
                  placeholder={PLACEHOLDER[k]}
                />
              </div>
            ))}
          </div>
          <p className="text-xs text-gray-500">
            Kosong = tidak berubah. Isi angka <strong>0</strong> juga ditolak (target nol tidak bermakna).
          </p>

          <PemilihTahunBulan
            bulan={bulan}
            tahun={tahun}
            bulanId={bulanId}
            idAwalan="paket-bulan-berlaku"
            onTahun={setTahun}
            onBulan={setBulanId}
            tanpaDataAwal
            domain="alquran"
            catatan="Target berlaku sebulan penuh dan seterusnya sampai diganti."
          />

          {peringatan && (
            <div className="space-y-2 rounded-lg bg-amber-50 p-3 text-sm text-amber-900">
              <p>{peringatan}</p>
              {aksesPenuh ? (
                <label className="flex items-start gap-2">
                  <input
                    type="checkbox"
                    className="mt-1"
                    checked={konfirmasi}
                    onChange={(e) => setKonfirmasi(e.target.checked)}
                  />
                  <span>Saya (Mudir/Admin) tetap ingin melanjutkan.</span>
                </label>
              ) : (
                <p className="text-xs">
                  Hanya Mudir/Admin yang dapat melanjutkan. Pilih bulan berjalan, atau minta Mudir/Admin.
                </p>
              )}
            </div>
          )}

          {galat && (
            <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-800">
              {galat}
            </p>
          )}
        </div>

        <div className="mt-4 flex flex-wrap justify-end gap-2">
          <button
            type="button"
            onClick={onBatal}
            disabled={sedang}
            className="rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 disabled:opacity-50"
          >
            Batal
          </button>
          <button
            type="button"
            onClick={() => void simpan()}
            disabled={sedang || !bisaSimpan}
            className="rounded-lg bg-kusafa px-3 py-2 text-sm font-medium text-white hover:bg-kusafa/90 disabled:opacity-50"
          >
            {sedang ? "Menyimpan..." : massal ? "Isi paket massal" : ubah ? "Simpan paket" : "Ajukan paket"}
          </button>
        </div>
      </div>
    </div>
  );
}
