import { useEffect, useState } from "react";
import { supabase } from "../lib/supabase";
import type { BarisKalender, HasilHariEfektif } from "../lib/kalender";
import { labelBulan } from "../lib/bulan";
import type { Domain } from "../lib/roles";

interface Props {
  baris: BarisKalender;
  domain: Domain;
  onBatal: () => void;
  onTersimpan: (pesan: string) => void;
}

function pesanGalat(e: unknown): string {
  if (e && typeof e === "object" && "message" in e) return String((e as { message: unknown }).message);
  return e instanceof Error ? e.message : String(e);
}

/**
 * Dialog isi Hari Efektif + keterangan untuk satu bulan/domain.
 * Bila RPC melaporkan santri terdampak (bulan sudah punya kehadiran), dialog
 * menampilkan konfirmasi berisi jumlahnya sebelum menyimpan dengan p_setuju=true.
 */
export default function DialogHariEfektif({ baris, domain, onBatal, onTersimpan }: Props) {
  const [he, setHe] = useState(baris.hari_efektif === null ? "" : String(baris.hari_efektif));
  const [ket, setKet] = useState(baris.keterangan ?? "");
  const [sedang, setSedang] = useState(false);
  const [galat, setGalat] = useState<string | null>(null);
  const [konfirmasi, setKonfirmasi] = useState<{ jumlah: number; baru: number } | null>(null);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape" && !sedang) onBatal();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onBatal, sedang]);

  async function simpan(setuju: boolean) {
    const angka = Number(he);
    if (he.trim() === "" || !Number.isInteger(angka) || angka < 0 || angka > 31) {
      setGalat("Hari Efektif harus angka bulat 0 sampai 31.");
      return;
    }
    setSedang(true);
    setGalat(null);
    try {
      const { data, error } = await supabase.rpc("simpan_hari_efektif", {
        p_bulan: baris.bulan,
        p_domain: domain,
        p_hari_efektif: angka,
        p_keterangan: ket.trim() === "" ? null : ket.trim(),
        p_setuju: setuju,
      });
      if (error) throw new Error(error.message);
      const hasil = (data ?? {}) as HasilHariEfektif;
      if (hasil.ok === false && hasil.perlu_konfirmasi) {
        setKonfirmasi({ jumlah: Number(hasil.jumlah_terdampak ?? 0), baru: angka });
        return;
      }
      if (!hasil.ok) throw new Error(hasil.pesan || "Gagal menyimpan Hari Efektif.");
      onTersimpan(
        `Hari Efektif ${labelBulan({
          id: baris.bulan,
          name: baris.nama,
          month_no: baris.month_no,
          hijri_year: baris.tahun,
        })} disimpan: ${hasil.hari_efektif} hari.`,
      );
    } catch (e) {
      setGalat(pesanGalat(e));
    } finally {
      setSedang(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-end bg-black/40 sm:items-center sm:justify-center" role="presentation">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="judul-he"
        className="max-h-[90vh] w-full overflow-y-auto rounded-t-2xl bg-white p-4 shadow-xl sm:max-w-lg sm:rounded-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 id="judul-he" className="text-base font-bold text-gray-900">
          Hari Efektif — {labelBulan({
            id: baris.bulan,
            name: baris.nama,
            month_no: baris.month_no,
            hijri_year: baris.tahun,
          })}
        </h2>
        <p className="mt-1 text-xs text-gray-600">
          Hari Efektif = jumlah hari belajar bulan ini. Nilai kecil bisa sah (libur panjang);
          jelaskan pada keterangan.
        </p>

        <div className="mt-3">
          <label htmlFor="he-angka" className="block text-sm font-medium text-gray-800">
            Hari Efektif <span className="text-red-700">(wajib)</span>
          </label>
          <input
            id="he-angka"
            type="number"
            inputMode="numeric"
            min={0}
            max={31}
            step={1}
            value={he}
            onChange={(e) => setHe(e.target.value)}
            className="mt-1 min-h-[44px] w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
          />
        </div>

        <div className="mt-3">
          <label htmlFor="he-keterangan" className="block text-sm font-medium text-gray-800">
            Keterangan <span className="font-normal text-gray-500">(boleh kosong)</span>
          </label>
          <input
            id="he-keterangan"
            type="text"
            maxLength={120}
            value={ket}
            onChange={(e) => setKet(e.target.value)}
            placeholder="Mis. libur akhir tahun, ujian, atau kegiatan lain."
            className="mt-1 min-h-[44px] w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
          />
          <p className="mt-1 text-xs text-gray-600">Teks pendek, maksimal 120 karakter.</p>
        </div>

        {galat && (
          <p role="alert" className="mt-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-800">
            {galat}
          </p>
        )}

        {konfirmasi ? (
          <div className="mt-3 rounded-lg bg-amber-50 p-3 text-sm text-amber-900 ring-1 ring-amber-200">
            <p className="font-semibold">Bulan ini sudah punya kehadiran.</p>
            <p className="mt-1">
              Mengubah Hari Efektif menjadi <strong>{konfirmasi.baru}</strong> hari akan memengaruhi{" "}
              <strong>{konfirmasi.jumlah} santri</strong> yang kehadirannya sudah tercatat.
              Lanjutkan?
            </p>
          </div>
        ) : null}

        <div className="mt-4 flex flex-wrap justify-end gap-2">
          <button
            type="button"
            onClick={onBatal}
            disabled={sedang}
            className="min-h-[44px] rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 disabled:opacity-50"
          >
            Batal
          </button>
          {konfirmasi ? (
            <button
              type="button"
              onClick={() => void simpan(true)}
              disabled={sedang}
              className="min-h-[44px] rounded-lg bg-amber-600 px-3 py-2 text-sm font-medium text-white hover:bg-amber-700 disabled:opacity-50"
            >
              {sedang ? "Menyimpan..." : `Tetap simpan (${konfirmasi.jumlah} santri)`}
            </button>
          ) : (
            <button
              type="button"
              onClick={() => void simpan(false)}
              disabled={sedang}
              className="min-h-[44px] rounded-lg bg-kusafa px-3 py-2 text-sm font-medium text-white hover:bg-kusafa/90 disabled:opacity-50"
            >
              {sedang ? "Menyimpan..." : "Simpan"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
