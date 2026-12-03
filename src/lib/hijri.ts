/**
 * Satu sumber hitung tanggal Hijriah hari ini (Umm al-Qura).
 *
 * Dipakai bersama oleh:
 * - header aplikasi (`AppLayout.tsx`), dan
 * - pemicu pengingat kalender (`KotakBelumLengkap.tsx`).
 *
 * Aturan:
 * - Zona waktu SELALU Asia/Jakarta, bukan zona perangkat.
 * - Nama bulan memakai ejaan aplikasi, dipetakan dari nomor bulan Hijriah
 *   GLOBAL 1-12 (Muharram = 1 ... Dzul Hijjah = 12), BUKAN nama dari Intl.
 * - `month_no` di database aplikasi adalah urutan tahun ajaran (Syawwal = 1),
 *   sehingga TIDAK boleh dipakai langsung untuk memetakan nama bulan global.
 * - Bila Intl Umm al-Qura tidak tersedia, fungsi mengembalikan null tanpa
 *   melempar galat. Pemanggil wajib menampilkan "tidak ada teks" dengan aman.
 */

export interface TanggalHijriah {
  /** Tanggal 1-31. */
  hari: number;
  /** Bulan Hijriah global 1-12 (Muharram = 1). */
  bulan: number;
  /** Tahun Hijriah, mis. 1448. */
  tahun: number;
  /** Ejaan aplikasi, mis. "Jumadal Akhir". */
  namaBulan: string;
  /** Ejaan ringkas untuk layar sempit, mis. "Jum. Akhir". */
  namaBulanSingkat: string;
}

/** Ejaan aplikasi per nomor bulan Hijriah global. */
const NAMA_BULAN: Record<number, { panjang: string; singkat: string }> = {
  1: { panjang: "Muharram", singkat: "Muh." },
  2: { panjang: "Shafar", singkat: "Shafar" },
  3: { panjang: "Rabiul Awwal", singkat: "Rab. Awwal" },
  4: { panjang: "Rabiul Akhir", singkat: "Rab. Akhir" },
  5: { panjang: "Jumadal Ula", singkat: "Jum. Ula" },
  6: { panjang: "Jumadal Akhir", singkat: "Jum. Akhir" },
  7: { panjang: "Rajab", singkat: "Rajab" },
  8: { panjang: "Sya'ban", singkat: "Sya'ban" },
  9: { panjang: "Ramadhan", singkat: "Ramadhan" },
  10: { panjang: "Syawwal", singkat: "Syawwal" },
  11: { panjang: "Dzul Qa'dah", singkat: "Dzul Qa'dah" },
  12: { panjang: "Dzul Hijjah", singkat: "Dzul Hijjah" },
};

/**
 * Jam yang bisa disuntikkan untuk uji E2E.
 * Uji memasang `window.__KUSAFA_JAM_UJI__ = "2026-12-03T05:00:00Z"` sebelum
 * halaman dimuat. Di produksi nilainya tidak ada, jadi memakai jam perangkat.
 */
export function jamSekarangUji(): Date {
  const nilai = (globalThis as { __KUSAFA_JAM_UJI__?: unknown }).__KUSAFA_JAM_UJI__;
  if (nilai instanceof Date) return nilai;
  if (typeof nilai === "string" || typeof nilai === "number") {
    const tanggal = new Date(nilai);
    if (!Number.isNaN(tanggal.getTime())) return tanggal;
  }
  return new Date();
}

/**
 * Hitung tanggal Hijriah untuk `jam` (bawaan: jam sekarang / jam uji).
 * Mengembalikan null bila Intl Umm al-Qura tidak tersedia atau hasilnya tidak
 * masuk akal. Tidak pernah melempar galat.
 */
export function hitungTanggalHijriah(jam: Date = jamSekarangUji()): TanggalHijriah | null {
  if (!(jam instanceof Date) || Number.isNaN(jam.getTime())) return null;
  try {
    const format = new Intl.DateTimeFormat("en-u-ca-islamic-umalqura", {
      timeZone: "Asia/Jakarta",
      day: "numeric",
      month: "numeric",
      year: "numeric",
    });
    // Sebagian browser diam-diam jatuh ke kalender lain. Itu dianggap
    // "Umm al-Qura tidak tersedia" supaya tanggal tidak salah.
    if (format.resolvedOptions().calendar !== "islamic-umalqura") return null;

    const bagian = format.formatToParts(jam);
    const ambil = (tipe: string) => bagian.find((b) => b.type === tipe)?.value ?? "";
    const hari = Number(ambil("day"));
    const bulan = Number(ambil("month"));
    const tahun = Number(ambil("year"));
    const nama = NAMA_BULAN[bulan];
    if (!Number.isFinite(hari) || !Number.isFinite(tahun) || !nama) return null;
    if (hari < 1 || hari > 31 || tahun < 1300 || tahun > 1700) return null;

    return {
      hari,
      bulan,
      tahun,
      namaBulan: nama.panjang,
      namaBulanSingkat: nama.singkat,
    };
  } catch {
    return null;
  }
}

/** Teks tanggal, mis. "23 Jumadal Akhir 1448 H" atau "23 Jum. Akhir 1448 H". */
export function teksTanggalHijriah(t: TanggalHijriah, ringkas = false): string {
  return `${t.hari} ${ringkas ? t.namaBulanSingkat : t.namaBulan} ${t.tahun} H`;
}

/**
 * Nomor bulan Hijriah GLOBAL dari `month_no` aplikasi (Syawwal = 1).
 * Bulan 0 (Data Awal) tidak punya padanan -> null.
 */
export function bulanGlobalDariApp(monthNo: number): number | null {
  if (monthNo < 1 || monthNo > 12) return null;
  return ((monthNo + 8) % 12) + 1;
}

/**
 * Apakah (tahun, bulan) tanggal Hijriah sudah MELEWATI (tahun, bulan) penanda.
 * Hanya bulan yang dibandingkan, bukan hari.
 */
export function bulanHijriahSudahLewat(
  tanggal: TanggalHijriah | null,
  tahunPenanda: number,
  bulanGlobalPenanda: number,
): boolean {
  if (!tanggal) return false;
  if (tanggal.tahun !== tahunPenanda) return tanggal.tahun > tahunPenanda;
  return tanggal.bulan > bulanGlobalPenanda;
}
