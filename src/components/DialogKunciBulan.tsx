import { useEffect, useState } from "react";
import { supabase } from "../lib/supabase";
import type { HasilKunci } from "../lib/kalender";
import { DOMAIN_LABEL, type Domain } from "../lib/roles";

interface Props {
  aksi: "kunci" | "buka";
  bulanId: string;
  label: string;
  domain: Domain;
  jumlahBelumLengkap: number;
  onBatal: () => void;
  onSelesai: (pesan: string) => void;
}

function pesanGalat(e: unknown): string {
  if (e && typeof e === "object" && "message" in e) return String((e as { message: unknown }).message);
  return e instanceof Error ? e.message : String(e);
}

/** Konfirmasi mengunci / membuka kunci satu bulan pada satu domain. */
export default function DialogKunciBulan({
  aksi,
  bulanId,
  label,
  domain,
  jumlahBelumLengkap,
  onBatal,
  onSelesai,
}: Props) {
  const [sedang, setSedang] = useState(false);
  const [galat, setGalat] = useState<string | null>(null);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape" && !sedang) onBatal();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onBatal, sedang]);

  async function jalankan() {
    setSedang(true);
    setGalat(null);
    try {
      const rpc = aksi === "kunci" ? "kunci_bulan" : "buka_kunci_bulan";
      const { data, error } = await supabase.rpc(rpc, { p_bulan: bulanId, p_domain: domain });
      if (error) throw new Error(error.message);
      const hasil = (data ?? {}) as HasilKunci;
      if (!hasil.ok) throw new Error("Gagal memproses kunci bulan.");
      onSelesai(
        aksi === "kunci"
          ? `${label} (${DOMAIN_LABEL[domain]}) dikunci.`
          : `Kunci ${label} (${DOMAIN_LABEL[domain]}) dibuka.`,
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
        aria-labelledby="judul-kunci-bulan"
        className="max-h-[90vh] w-full overflow-y-auto rounded-t-2xl bg-white p-4 shadow-xl sm:max-w-lg sm:rounded-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 id="judul-kunci-bulan" className="text-base font-bold text-gray-900">
          {aksi === "kunci" ? "Kunci bulan" : "Buka kunci bulan"}
        </h2>
        <p className="mt-2 text-sm text-gray-800">
          {label} · {DOMAIN_LABEL[domain]}
        </p>

        {aksi === "kunci" ? (
          <div className="mt-3 rounded-lg bg-amber-50 px-3 py-3 text-sm text-amber-900 ring-1 ring-amber-200">
            <p className="font-semibold">Data belum lengkap: {jumlahBelumLengkap} halaqah</p>
            <p className="mt-1 text-xs">
              Dihitung dari halaqah aktif di domain ini yang masih punya santri aktif tanpa baris
              kehadiran pada bulan tersebut. Setelah dikunci, pengampu tidak bisa mengisi capaian
              bulan ini.
            </p>
          </div>
        ) : (
          <p className="mt-3 rounded-lg bg-sky-50 px-3 py-2 text-sm text-sky-900 ring-1 ring-sky-200">
            Membuka kunci membuat pengampu dapat mengisi kembali bulan ini. Tindakan ini dicatat di
            log perubahan.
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
            onClick={() => void jalankan()}
            disabled={sedang}
            className={
              "min-h-[44px] rounded-lg px-3 py-2 text-sm font-medium text-white disabled:opacity-50 " +
              (aksi === "kunci" ? "bg-amber-600 hover:bg-amber-700" : "bg-kusafa hover:bg-kusafa/90")
            }
          >
            {sedang ? "Memproses..." : aksi === "kunci" ? "Kunci bulan" : "Buka kunci"}
          </button>
        </div>
      </div>
    </div>
  );
}
