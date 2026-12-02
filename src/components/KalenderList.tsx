import { labelBulan } from "../lib/bulan";
import type { BarisKalender } from "../lib/kalender";
import { DOMAIN_LABEL, type Domain } from "../lib/roles";

interface Props {
  baris: BarisKalender[];
  domain: Domain;
  bolehBukaKunci: boolean;
  onUbah: (b: BarisKalender) => void;
  onKunci: (b: BarisKalender) => void;
  onBuka: (b: BarisKalender) => void;
}

function label(b: BarisKalender): string {
  return labelBulan({ id: b.bulan, name: b.nama, month_no: b.month_no, hijri_year: b.tahun });
}

function StatusKunci({ b }: { b: BarisKalender }) {
  if (b.bulan_nol) return <span className="text-xs text-gray-500">Tidak berlaku</span>;
  if (b.terkunci) {
    return (
      <span className="inline-flex items-center gap-1 rounded bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-900 ring-1 ring-amber-300">
        <span aria-hidden>🔒</span> Terkunci
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-800 ring-1 ring-emerald-200">
      <span aria-hidden>✓</span> Terbuka
    </span>
  );
}

function HariEfektif({ b }: { b: BarisKalender }) {
  if (b.bulan_nol) return <span className="text-xs text-gray-500">—</span>;
  if (b.hari_efektif === null) {
    return (
      <span className="inline-flex items-center gap-1 text-xs font-medium text-amber-800">
        <span aria-hidden>⚠</span> belum diatur
      </span>
    );
  }
  return <span className="font-semibold text-gray-900">{b.hari_efektif} hari</span>;
}

function Aksi({
  b,
  domain,
  bolehBukaKunci,
  onUbah,
  onKunci,
  onBuka,
  ringkas,
}: Props & { b: BarisKalender; ringkas: boolean }) {
  if (b.bulan_nol) {
    return <span className="text-xs text-gray-500">Tidak ada isian</span>;
  }
  const kelas =
    "inline-flex min-h-[44px] items-center justify-center rounded-lg px-3 py-2 text-sm font-medium " +
    (ringkas ? "w-full " : "");
  return (
    <div className={ringkas ? "grid gap-2" : "flex flex-wrap gap-2"}>
      <button
        type="button"
        onClick={() => onUbah(b)}
        className={kelas + " border border-gray-300 text-gray-700 hover:bg-gray-50"}
      >
        Ubah Hari Efektif
      </button>
      {!b.terkunci && (
        <button
          type="button"
          onClick={() => onKunci(b)}
          className={kelas + " bg-amber-600 text-white hover:bg-amber-700"}
        >
          Kunci
        </button>
      )}
      {b.terkunci && bolehBukaKunci && (
        <button
          type="button"
          onClick={() => onBuka(b)}
          className={kelas + " bg-kusafa text-white hover:bg-kusafa/90"}
        >
          Buka kunci
        </button>
      )}
      {b.terkunci && !bolehBukaKunci && (
        <span className="self-center text-xs text-gray-600">Buka kunci hanya Mudir/Admin</span>
      )}
      <span className="sr-only">{DOMAIN_LABEL[domain]}</span>
    </div>
  );
}

/** Daftar bulan 0-12: tabel di desktop, kartu di HP (tanpa geser samping). */
export default function KalenderList(props: Props) {
  const { baris, domain } = props;
  return (
    <>
      <div className="hidden overflow-x-auto rounded-xl bg-white ring-1 ring-black/5 md:block">
        <table className="w-full border-collapse text-sm">
          <thead className="bg-kusafa-light text-left text-xs uppercase tracking-wide text-kusafa">
            <tr>
              <th scope="col" className="px-3 py-2">Bulan</th>
              <th scope="col" className="px-3 py-2">Hari Efektif</th>
              <th scope="col" className="px-3 py-2">Keterangan</th>
              <th scope="col" className="px-3 py-2">Status kunci</th>
              <th scope="col" className="px-3 py-2">Data belum lengkap</th>
              <th scope="col" className="px-3 py-2">Aksi</th>
            </tr>
          </thead>
          <tbody>
            {baris.map((b) => (
              <tr key={b.bulan} className="border-t border-black/5 align-top">
                <th scope="row" className="max-w-[16rem] px-3 py-2 text-left font-medium text-gray-900">
                  <span className="block break-words">{label(b)}</span>
                  {b.berjalan && (
                    <span className="mt-1 inline-block rounded bg-sky-100 px-1.5 py-0.5 text-[11px] font-medium text-sky-900 ring-1 ring-sky-300">
                      Bulan berjalan
                    </span>
                  )}
                </th>
                <td className="whitespace-nowrap px-3 py-2">
                  <HariEfektif b={b} />
                </td>
                <td className="max-w-[14rem] px-3 py-2 text-xs text-gray-700">
                  <span className="break-words">{b.keterangan || "—"}</span>
                </td>
                <td className="px-3 py-2">
                  <StatusKunci b={b} />
                </td>
                <td className="whitespace-nowrap px-3 py-2 text-sm">
                  {b.bulan_nol ? (
                    <span className="text-xs text-gray-500">—</span>
                  ) : (
                    <span className={b.jumlah_belum_lengkap > 0 ? "font-semibold text-amber-800" : "text-emerald-800"}>
                      {b.jumlah_belum_lengkap} halaqah
                    </span>
                  )}
                </td>
                <td className="px-3 py-2">
                  <Aksi {...props} b={b} ringkas={false} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid gap-3 md:hidden">
        {baris.map((b) => (
          <article key={b.bulan} className="rounded-xl bg-white p-4 ring-1 ring-black/5">
            <h3 className="break-words text-sm font-bold text-gray-900">{label(b)}</h3>
            {b.berjalan && (
              <span className="mt-1 inline-block rounded bg-sky-100 px-1.5 py-0.5 text-[11px] font-medium text-sky-900 ring-1 ring-sky-300">
                Bulan berjalan
              </span>
            )}
            <dl className="mt-3 grid grid-cols-[7.5rem_1fr] gap-x-2 gap-y-1.5 text-sm">
              <dt className="text-gray-600">Hari Efektif</dt>
              <dd><HariEfektif b={b} /></dd>
              <dt className="text-gray-600">Keterangan</dt>
              <dd className="break-words text-gray-900">{b.keterangan || "—"}</dd>
              <dt className="text-gray-600">Status kunci</dt>
              <dd><StatusKunci b={b} /></dd>
              <dt className="text-gray-600">Belum lengkap</dt>
              <dd>{b.bulan_nol ? "—" : `${b.jumlah_belum_lengkap} halaqah`}</dd>
            </dl>
            <div className="mt-3">
              <Aksi {...props} b={b} ringkas />
            </div>
          </article>
        ))}
        {baris.length === 0 && (
          <p className="rounded-xl bg-white p-4 text-sm text-gray-600 ring-1 ring-black/5">
            Belum ada data bulan untuk {DOMAIN_LABEL[domain]}.
          </p>
        )}
      </div>
    </>
  );
}
