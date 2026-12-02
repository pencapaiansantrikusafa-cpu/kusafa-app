import { useEffect, useState } from "react";
import PemilihTahunBulan, { type BulanData } from "./PemilihTahunBulan";
import { supabase } from "../lib/supabase";
import { labelBulan } from "../lib/bulan";
import type { Domain } from "../lib/roles";

interface Props {
  bulan: BulanData[];
  aktifId: string;
  domain: Domain;
  onBatal: () => void;
  onTersimpan: (bulanId: string, label: string) => void;
}

function pesanGalat(e: unknown): string {
  if (e && typeof e === "object" && "message" in e) return String((e as { message: unknown }).message);
  return e instanceof Error ? e.message : String(e);
}

/**
 * Dialog ganti "bulan berjalan" (penanda global, hanya Mudir/Admin).
 * Menjelaskan akibatnya sebelum menyimpan; bulan 0 tidak ditawarkan.
 */
export default function DialogGantiBulanBerjalan({
  bulan,
  aktifId,
  domain,
  onBatal,
  onTersimpan,
}: Props) {
  const sekarang = bulan.find((b) => b.id === aktifId);
  const [tahun, setTahun] = useState<number | "">(sekarang ? Number(sekarang.hijri_year) : "");
  const [bulanId, setBulanId] = useState(aktifId);
  const [sedang, setSedang] = useState(false);
  const [galat, setGalat] = useState<string | null>(null);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape" && !sedang) onBatal();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onBatal, sedang]);

  const pilihan = bulan.find((b) => b.id === bulanId);

  async function simpan() {
    if (!bulanId) {
      setGalat("Pilih bulan berjalan terlebih dahulu.");
      return;
    }
    setSedang(true);
    setGalat(null);
    try {
      const { data, error } = await supabase.rpc("set_bulan_berjalan", { p_bulan: bulanId });
      if (error) throw new Error(error.message);
      const hasil = data as { ok?: boolean; bulan_berjalan?: string } | null;
      if (!hasil?.ok) throw new Error("Gagal mengganti bulan berjalan.");
      onTersimpan(
        bulanId,
        pilihan
          ? labelBulan({
              id: pilihan.id,
              name: pilihan.name,
              month_no: pilihan.month_no,
              hijri_year: pilihan.hijri_year,
            })
          : "bulan baru",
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
        aria-labelledby="judul-bulan-berjalan"
        className="max-h-[90vh] w-full overflow-y-auto rounded-t-2xl bg-white p-4 shadow-xl sm:max-w-lg sm:rounded-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 id="judul-bulan-berjalan" className="text-base font-bold text-gray-900">
          Ganti bulan berjalan
        </h2>
        <p className="mt-1 text-xs text-gray-600">
          Bulan berjalan adalah penanda global untuk semua domain. Perubahan ini hanya untuk
          Mudir/Admin.
        </p>

        <ul className="mt-3 space-y-1 rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-900 ring-1 ring-amber-200">
          <li>• Bulan sebelum bulan baru menjadi <strong>“lewat”</strong> untuk perubahan target.</li>
          <li>• Bulan baru menjadi <strong>pilihan default</strong> di Capaian, Input, dan Target.</li>
          <li>• Kotak <strong>“Data belum lengkap”</strong> memeriksa sampai bulan ini.</li>
        </ul>

        <div className="mt-3">
          <PemilihTahunBulan
            bulan={bulan}
            tahun={tahun}
            bulanId={bulanId}
            onTahun={(t) => {
              setTahun(t);
              const pertama = bulan
                .filter((b) => Number(b.hijri_year) === Number(t) && b.month_no > 0)
                .sort((a, b) => a.month_no - b.month_no)[0];
              if (pertama) setBulanId(pertama.id);
            }}
            onBulan={setBulanId}
            idAwalan="ganti-bulan-berjalan"
            tanpaDataAwal
            domain={domain}
          />
        </div>

        {pilihan && (
          <p className="mt-3 rounded-lg bg-gray-50 px-3 py-2 text-sm text-gray-800">
            Bulan berjalan baru: <strong>{labelBulan(pilihan)}</strong>
          </p>
        )}

        {galat && (
          <p role="alert" className="mt-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-800">
            {galat}
          </p>
        )}

        <div className="mt-4 flex flex-wrap justify-end gap-2">
          <button
            type="button"
            onClick={onBatal}
            disabled={sedang}
            className="min-h-[44px] rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 disabled:opacity-50"
          >
            Batal
          </button>
          <button
            type="button"
            onClick={() => void simpan()}
            disabled={sedang || !bulanId || bulanId === aktifId}
            className="min-h-[44px] rounded-lg bg-kusafa px-3 py-2 text-sm font-medium text-white hover:bg-kusafa/90 disabled:opacity-50"
          >
            {sedang ? "Menyimpan..." : "Ganti bulan berjalan"}
          </button>
        </div>
      </div>
    </div>
  );
}
