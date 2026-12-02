import type { Domain } from "./roles";

/** Satu baris `kalender_matriks()` = satu bulan pada satu domain. */
export interface BarisKalender {
  tahun: number;
  bulan: string;
  month_no: number;
  nama: string;
  domain: Domain;
  hari_efektif: number | null;
  keterangan: string | null;
  terkunci: boolean;
  jumlah_belum_lengkap: number;
  berjalan: boolean;
  bulan_nol: boolean;
  hijri_year_efektif: number;
}

/** Bentuk balasan RPC `kalender_matriks()`. */
export interface MatriksKalender {
  boleh: boolean;
  bulan_berjalan?: string;
  matriks?: BarisKalender[];
}

/** Hasil `simpan_hari_efektif`. */
export interface HasilHariEfektif {
  ok: boolean;
  perlu_konfirmasi?: boolean;
  jumlah_terdampak?: number;
  hari_efektif_lama?: number | null;
  hari_efektif_baru?: number;
  pesan?: string;
  hari_efektif?: number;
  keterangan?: string | null;
}

/** Hasil `kunci_bulan` / `buka_kunci_bulan`. */
export interface HasilKunci {
  ok: boolean;
  terkunci: boolean;
  jumlah_belum_lengkap?: number;
}

/** Bulan unik untuk pemilih (dari matriks semua domain). */
export function bulanUnik(matriks: BarisKalender[]): Array<{
  id: string;
  month_no: number;
  name: string;
  hijri_year: number;
}> {
  const peta = new Map<string, { id: string; month_no: number; name: string; hijri_year: number }>();
  for (const r of matriks) {
    if (!peta.has(r.bulan)) {
      peta.set(r.bulan, {
        id: r.bulan,
        month_no: r.month_no,
        name: r.nama,
        hijri_year: r.tahun,
      });
    }
  }
  return [...peta.values()].sort((a, b) => a.hijri_year - b.hijri_year || a.month_no - b.month_no);
}
