import { useEffect, useMemo, useState } from "react";
import {
  ambilRiwayat,
  STATUS_GAYA,
  STATUS_LABEL,
  type RiwayatBaris,
  type MatriksPaket,
} from "../lib/target";
import { angka } from "../lib/laporan";
import { supabase } from "../lib/supabase";
import { labelBulan } from "../lib/bulan";

interface Props {
  baris: MatriksPaket;
  onTutup: () => void;
}

/** Urutan baku bidang paket. */
const URUT_BIDANG: Record<string, number> = { tilawah: 0, tahfidz: 1, kitabah: 2 };

/**
 * Riwayat target SATU SANTRI Al Qur'an (T7d [2/2]): dirinci PER BIDANG dan
 * dikelompokkan PER PAKET (`pengajuan_id`), membaca RPC `riwayat_target` untuk
 * Tilawah, Tahfidz, dan Kitabah lalu menggabungkannya.
 */
export default function DialogRiwayatSantri({ baris, onTutup }: Props) {
  const [semua, setSemua] = useState<RiwayatBaris[] | null>(null);
  const [galat, setGalat] = useState<string | null>(null);

  useEffect(() => {
    let aktif = true;
    void (async () => {
      try {
        const [tilawah, tahfidz, kitabah] = await Promise.all([
          ambilRiwayatKode(baris.student_id, "tilawah"),
          ambilRiwayatKode(baris.student_id, "tahfidz"),
          ambilRiwayatKode(baris.student_id, "kitabah"),
        ]);
        if (!aktif) return;
        const gabung = [...tilawah, ...tahfidz, ...kitabah].sort(
          (a, b) =>
            b.hijri_year - a.hijri_year ||
            b.month_no - a.month_no ||
            (b.created_at ?? "").localeCompare(a.created_at ?? ""),
        );
        setSemua(gabung);
      } catch (e) {
        if (aktif) setGalat(e instanceof Error ? e.message : String(e));
      }
    })();
    return () => {
      aktif = false;
    };
  }, [baris.student_id]);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onTutup();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onTutup]);

  /** Kelompokkan per paket: kunci `pengajuan_id` atau id baris bila kosong (data lama). */
  const paket = useMemo(() => {
    if (!semua) return [];
    const grup = new Map<string, RiwayatBaris[]>();
    for (const r of semua) {
      const kunci = r.pengajuan_id ?? `lama-${r.id}`;
      const arr = grup.get(kunci) ?? [];
      arr.push(r);
      grup.set(kunci, arr);
    }
    return [...grup.entries()].map(([kunci, daftar]) => ({
      kunci,
      daftar: [...daftar].sort(
        (a, b) => (URUT_BIDANG[a.bidang ?? ""] ?? 9) - (URUT_BIDANG[b.bidang ?? ""] ?? 9),
      ),
      bulan: daftar[0]?.bulan_berlaku ?? "",
      hijri: daftar[0]?.hijri_year ?? 0,
      status: daftar[0]?.status ?? "diajukan",
      dibuat: daftar[0]?.created_at ?? "",
    }));
  }, [semua]);

  return (
    <div className="fixed inset-0 z-50 flex items-end bg-black/40 sm:items-center sm:justify-center" role="presentation">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="judul-riwayat-santri"
        className="max-h-[85vh] w-full overflow-y-auto rounded-t-2xl bg-white p-4 shadow-xl sm:max-w-2xl sm:rounded-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-2">
          <div>
            <h2 id="judul-riwayat-santri" className="text-base font-bold text-gray-900">
              Riwayat target santri
            </h2>
            <p className="text-xs text-gray-600">{baris.nama}</p>
          </div>
          <button
            type="button"
            onClick={onTutup}
            className="rounded-lg border border-gray-300 px-2.5 py-1 text-sm text-gray-700"
          >
            Tutup
          </button>
        </div>

        {galat && (
          <p role="alert" className="mt-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-800">
            Gagal memuat riwayat: {galat}
          </p>
        )}
        {semua === null && !galat && <p className="mt-3 text-sm text-gray-600">Memuat riwayat...</p>}
        {semua !== null && semua.length === 0 && (
          <p className="mt-3 text-sm text-gray-600">Belum ada target Al Qur'an untuk santri ini.</p>
        )}

        {paket.length > 0 && (
          <ol className="mt-3 space-y-2">
            {paket.map((p) => (
              <li key={p.kunci} className="rounded-lg bg-gray-50 p-3 text-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-medium text-gray-900">
                    Paket · berlaku{" "}
                    {labelBulan({
                      id: p.daftar[0]?.effective_month_id ?? "",
                      name: p.bulan,
                      month_no: p.daftar[0]?.month_no ?? 0,
                      hijri_year: p.hijri,
                    })}
                  </p>
                  <span className={"rounded px-1.5 py-0.5 text-xs font-medium " + STATUS_GAYA[p.status]}>
                    {STATUS_LABEL[p.status]}
                  </span>
                </div>
                <table className="mt-2 w-full border-collapse text-xs">
                  <thead>
                    <tr className="text-left text-gray-500">
                      <th scope="col" className="py-0.5 pr-2 font-medium">Bidang</th>
                      <th scope="col" className="py-0.5 pr-2 font-medium">Target</th>
                      <th scope="col" className="py-0.5 pr-2 font-medium">Pengaju</th>
                      <th scope="col" className="py-0.5 pr-2 font-medium">Penyetuju / penolak</th>
                      <th scope="col" className="py-0.5 font-medium">Catatan</th>
                    </tr>
                  </thead>
                  <tbody>
                    {p.daftar.map((r) => (
                      <tr key={r.id} className="border-t border-black/5 align-top">
                        <th scope="row" className="py-1 pr-2 text-left font-medium text-gray-800">
                          {r.bidang_nama ?? "—"}
                        </th>
                        <td className="whitespace-nowrap py-1 pr-2 text-gray-800">
                          {angka(r.amount)} {r.amount_period === "harian" ? "/hari" : "/bulan"}
                          {r.status === "ditolak" && r.alasan_tolak && (
                            <span className="block text-red-700">Alasan: {r.alasan_tolak}</span>
                          )}
                        </td>
                        <td className="py-1 pr-2 text-gray-700">{r.pengaju ?? "—"}</td>
                        <td className="py-1 pr-2 text-gray-700">
                          {r.penyetuju ?? r.penolak ?? "—"}
                        </td>
                        <td className="py-1 text-gray-600">{r.note ?? "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <p className="mt-1 text-[10px] text-gray-500">
                  Dibuat {p.dibuat ? new Date(p.dibuat).toLocaleString("id-ID") : "—"}
                </p>
              </li>
            ))}
          </ol>
        )}

        <p className="mt-3 text-xs text-gray-600">
          Target lama tidak dihapus: mengubah paket membuat baris baru, sehingga riwayat tetap utuh. Hanya
          target <strong>disetujui</strong> yang dipakai laporan.
        </p>
      </div>
    </div>
  );
}

/** Riwayat satu kode bidang Al Qur'an untuk satu santri (id subject dibaca dari `subjects`). */
async function ambilRiwayatKode(studentId: string, kode: string): Promise<RiwayatBaris[]> {
  const { data, error } = await supabase
    .from("subjects")
    .select("id")
    .eq("domain", "alquran")
    .eq("code", kode)
    .maybeSingle();
  if (error) throw new Error(error.message);
  const subjectId = (data as { id?: string } | null)?.id;
  if (!subjectId) return [];
  return ambilRiwayat(subjectId, studentId, null);
}
