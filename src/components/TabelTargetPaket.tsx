import {
  STATUS_GAYA,
  type TargetStatus,
} from "../lib/target";

/** Satu baris matriks (satu santri) + status ringkas dari RPC `target_paket_matriks`. */
export type BarisPaket = {
  student_id: string;
  nis: string | null;
  nama: string;
  tilawah: number | null;
  tahfidz: number | null;
  kitabah: number | null;
  tilawah_menunggu: number | null;
  tahfidz_menunggu: number | null;
  kitabah_menunggu: number | null;
  pengajuan_id: string | null;
  berlaku_mulai: string;
  status: string;
  pengaju: string | null;
  penyetuju: string | null;
};

/** Warna lencana status ringkas (teks selalu ikut, jangan warna saja). */
const GAYA_RINGKAS: Record<string, string> = {
  Menunggu: "bg-amber-100 text-amber-900",
  Disetujui: "bg-emerald-50 text-emerald-800",
  "Belum ada target": "bg-gray-100 text-gray-600",
};

function lencanaStatus(status: string): string {
  return GAYA_RINGKAS[status] ?? STATUS_GAYA[(status as TargetStatus)] ?? "bg-gray-100 text-gray-600";
}

/** Angka sel: "-" bila kosong; "berlaku -> menunggu" bila ada pengajuan berbeda. */
function selNilai(berlaku: number | null, menunggu: number | null) {
  const teksBerlaku = berlaku === null || berlaku === undefined ? "–" : Number.isInteger(berlaku) ? String(berlaku) : berlaku.toFixed(1);
  if (menunggu === null || menunggu === undefined) {
    return <span className="whitespace-nowrap text-sm text-gray-800">{teksBerlaku}</span>;
  }
  const teksMenunggu = Number.isInteger(menunggu) ? String(menunggu) : menunggu.toFixed(1);
  if (teksBerlaku === "–") {
    return (
      <span className="whitespace-nowrap text-sm">
        <span className="text-gray-400">–</span>
        <span className="text-gray-500"> → </span>
        <span className="font-semibold text-amber-800">{teksMenunggu}</span>
        <span className="ml-1 text-[10px] font-medium text-amber-700">menunggu</span>
      </span>
    );
  }
  return (
    <span className="whitespace-nowrap text-sm">
      <span className="text-gray-800">{teksBerlaku}</span>
      <span className="text-gray-500"> → </span>
      <span className="font-semibold text-amber-800">{teksMenunggu}</span>
      <span className="ml-1 text-[10px] font-medium text-amber-700">menunggu</span>
    </span>
  );
}

interface Props {
  baris: BarisPaket[];
  halaqahKode: string;
  pengampu: string;
  bolehSetujui: boolean;
  /** Profil pemakai (untuk tombol Batalkan hanya pengaju). */
  profileId: string | null;
  sedang: boolean;
  onSetujuiSemua: () => void;
  onAksi: (jenis: "setujui" | "tolak" | "batalkan", baris: BarisPaket) => void;
  onUbah: (baris: BarisPaket) => void;
  onRiwayat: (baris: BarisPaket) => void;
}

/**
 * Tabel target Al Qur'an SATU PAKET per santri (T7d [2/2]).
 * Kolom: Sasaran | Tilawah (hal/hari) | Tahfidz (baris/hari) | Kitabah (hal/hari)
 * | Berlaku mulai | Status | Pengaju/penyetuju | Aksi.
 * HP 360 px: kartu per santri dengan tiga nilai berjajar, tanpa tabel lebar.
 */
export default function TabelTargetPaket({
  baris,
  halaqahKode,
  pengampu,
  bolehSetujui,
  profileId,
  sedang,
  onSetujuiSemua,
  onAksi,
  onUbah,
  onRiwayat,
}: Props) {
  const adaMenunggu = baris.some((b) => b.status === "Menunggu");

  function tombolAksi(b: BarisPaket) {
    const bolehBatalkan = b.status === "Menunggu" && !!b.pengajuan_id;
    return (
      <div className="flex flex-wrap gap-1.5">
        {b.status === "Menunggu" && bolehSetujui && b.pengajuan_id && (
          <>
            <button
              type="button"
              disabled={sedang}
              onClick={() => onAksi("setujui", b)}
              className="rounded border border-emerald-300 bg-white px-2 py-1 text-xs font-medium text-emerald-800 hover:bg-emerald-50"
            >
              Setujui
            </button>
            <button
              type="button"
              disabled={sedang}
              onClick={() => onAksi("tolak", b)}
              className="rounded border border-red-300 bg-white px-2 py-1 text-xs font-medium text-red-700 hover:bg-red-50"
            >
              Tolak
            </button>
          </>
        )}
        {bolehBatalkan && (
          <button
            type="button"
            disabled={sedang}
            onClick={() => onAksi("batalkan", b)}
            className="rounded border border-gray-300 bg-white px-2 py-1 text-xs font-medium text-gray-700 hover:bg-gray-50"
          >
            Batalkan
          </button>
        )}
        <button
          type="button"
          disabled={sedang}
          onClick={() => onUbah(b)}
          className="rounded border border-kusafa/40 bg-white px-2 py-1 text-xs font-medium text-kusafa hover:bg-kusafa-light"
        >
          Ubah
        </button>
        <button
          type="button"
          onClick={() => onRiwayat(b)}
          className="rounded border border-gray-300 bg-white px-2 py-1 text-xs text-gray-700 hover:bg-gray-50"
        >
          Riwayat
        </button>
      </div>
    );
  }

  function namaSasaran(b: BarisPaket) {
    return halaqahKode ? `${b.nama} (${halaqahKode})` : b.nama;
  }

  function teksPengaju(b: BarisPaket) {
    const pengaju = b.pengaju ?? "–";
    if (b.status === "Menunggu") return `Pengaju: ${pengaju}`;
    if (b.status === "Disetujui") return `Pengaju: ${pengaju}${b.penyetuju ? ` · Disetujui: ${b.penyetuju}` : ""}`;
    return `Pengaju: ${pengaju}`;
  }

  return (
    <>
      {/* HP 360 px: kartu per santri, tiga nilai berjajar, tanpa geser samping. */}
      <ul className="divide-y divide-black/5 lg:hidden">
        {baris.map((b) => (
          <li key={b.student_id} className="px-4 py-3">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-gray-900">{namaSasaran(b)}</p>
                <p className="mt-0.5 text-xs text-gray-600">Mulai {b.berlaku_mulai || "–"}</p>
              </div>
              <span
                className={
                  "shrink-0 rounded px-1.5 py-0.5 text-xs font-medium " + lencanaStatus(b.status)
                }
              >
                {b.status}
              </span>
            </div>
            <div className="mt-2 grid grid-cols-3 gap-2 text-center">
              <div className="rounded bg-gray-50 px-1 py-1.5 ring-1 ring-black/5">
                <p className="text-[10px] font-medium uppercase tracking-wide text-gray-500">Tilawah</p>
                <p className="mt-0.5 text-sm font-semibold text-gray-900">
                  {b.tilawah === null ? "–" : Number.isInteger(b.tilawah) ? b.tilawah : b.tilawah.toFixed(1)}
                </p>
                {b.tilawah_menunggu !== null && (
                  <p className="text-[10px] font-medium text-amber-700">→ {b.tilawah_menunggu}</p>
                )}
              </div>
              <div className="rounded bg-gray-50 px-1 py-1.5 ring-1 ring-black/5">
                <p className="text-[10px] font-medium uppercase tracking-wide text-gray-500">Tahfidz</p>
                <p className="mt-0.5 text-sm font-semibold text-gray-900">
                  {b.tahfidz === null ? "–" : Number.isInteger(b.tahfidz) ? b.tahfidz : b.tahfidz.toFixed(1)}
                </p>
                {b.tahfidz_menunggu !== null && (
                  <p className="text-[10px] font-medium text-amber-700">→ {b.tahfidz_menunggu}</p>
                )}
              </div>
              <div className="rounded bg-gray-50 px-1 py-1.5 ring-1 ring-black/5">
                <p className="text-[10px] font-medium uppercase tracking-wide text-gray-500">Kitabah</p>
                <p className="mt-0.5 text-sm font-semibold text-gray-900">
                  {b.kitabah === null ? "–" : Number.isInteger(b.kitabah) ? b.kitabah : b.kitabah.toFixed(1)}
                </p>
                {b.kitabah_menunggu !== null && (
                  <p className="text-[10px] font-medium text-amber-700">→ {b.kitabah_menunggu}</p>
                )}
              </div>
            </div>
            <p className="mt-1.5 text-xs text-gray-600">{teksPengaju(b)}</p>
            <div className="mt-2">{tombolAksi(b)}</div>
          </li>
        ))}
        {baris.length === 0 && (
          <li className="px-4 py-8 text-center text-sm text-gray-600">Belum ada santri pada halaqah ini.</li>
        )}
      </ul>

      {/* Desktop: satu baris per santri. */}
      <div className="hidden w-full overflow-x-auto lg:block">
        <table className="w-full min-w-[960px] border-collapse text-sm">
          <thead>
            <tr className="bg-kusafa-light text-xs uppercase tracking-wide text-kusafa">
              <th scope="col" className="px-3 py-2 text-left">Sasaran</th>
              <th scope="col" className="px-3 py-2 text-left">Tilawah <span className="font-normal normal-case">(halaman/hari)</span></th>
              <th scope="col" className="px-3 py-2 text-left">Tahfidz <span className="font-normal normal-case">(baris/hari)</span></th>
              <th scope="col" className="px-3 py-2 text-left">Kitabah <span className="font-normal normal-case">(halaman/hari)</span></th>
              <th scope="col" className="px-3 py-2 text-left">Berlaku mulai</th>
              <th scope="col" className="px-3 py-2 text-left">Status</th>
              <th scope="col" className="px-3 py-2 text-left">Pengaju / penyetuju</th>
              <th scope="col" className="px-3 py-2 text-left">Aksi</th>
            </tr>
          </thead>
          <tbody>
            {baris.map((b) => (
              <tr key={b.student_id} className="border-t border-black/5 align-top">
                <th scope="row" className="px-3 py-3 text-left font-medium text-gray-900">
                  {namaSasaran(b)}
                  {b.nis && <span className="block text-[11px] font-normal text-gray-500">NIS {b.nis}</span>}
                </th>
                <td className="px-3 py-3">{selNilai(b.tilawah, b.tilawah_menunggu)}</td>
                <td className="px-3 py-3">{selNilai(b.tahfidz, b.tahfidz_menunggu)}</td>
                <td className="px-3 py-3">{selNilai(b.kitabah, b.kitabah_menunggu)}</td>
                <td className="whitespace-nowrap px-3 py-3 text-gray-800">{b.berlaku_mulai || "–"}</td>
                <td className="px-3 py-3">
                  <span
                    className={
                      "inline-block rounded px-1.5 py-0.5 text-xs font-medium " + lencanaStatus(b.status)
                    }
                  >
                    {b.status}
                  </span>
                </td>
                <td className="px-3 py-3 text-xs text-gray-700">{teksPengaju(b)}</td>
                <td className="px-3 py-3">{tombolAksi(b)}</td>
              </tr>
            ))}
            {baris.length === 0 && (
              <tr>
                <td colSpan={8} className="px-4 py-8 text-center text-sm text-gray-600">
                  Belum ada santri pada halaqah ini.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {adaMenunggu && bolehSetujui && baris.length > 0 && (
        <div className="border-t border-black/5 px-4 py-3">
          <button
            type="button"
            disabled={sedang}
            onClick={onSetujuiSemua}
            className="rounded-lg bg-emerald-600 px-3 py-2 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
          >
            Setujui semua target halaqah ini
          </button>
          <p className="mt-1 text-xs text-gray-600">
            Halaqah {halaqahKode}{pengampu ? ` - ${pengampu}` : ""}: menyetujui semua paket yang masih menunggu.
          </p>
        </div>
      )}
    </>
  );
}
