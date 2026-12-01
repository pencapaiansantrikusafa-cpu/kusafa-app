/** Format seragam label bulan Hijriyah dengan aturan TA:
 *  - bulan 1-3 = tahun hijriah TA (hijri_year)
 *  - bulan 4-12 = TA+1 (hijri_year + 1)
 *  - bulan 0 = "Data Awal (TA <TA>)"
 *  - Output: "Rabiul Akhir 1448 H (TA 1447)" (contoh untuk bulan 7 di TA 1447)
 */

/** Data bulan yang dibutuhkan untuk format label. */
export interface BulanLabelData {
  id: string;
  name: string;
  month_no: number;
  hijri_year: number; // tahun ajaran (TA) dari academic_years
}

/** Tahun hijriah efektif per bulan: 1-3 = TA, 4-12 = TA+1. */
export function hijriEfektif(month_no: number, hijri_year: number): number {
  if (month_no >= 4) return hijri_year + 1;
  return hijri_year;
}

/** Membuat label seragam untuk satu bulan.
 *  @returns "Rabiul Akhir 1448 H (TA 1447)" atau "Data Awal (TA 1447)" untuk bulan 0.
 */
export function labelBulan(b: BulanLabelData): string {
  if (b.month_no === 0) {
    return `Data Awal (TA ${b.hijri_year})`;
  }
  const hijri = hijriEfektif(b.month_no, b.hijri_year);
  return `${b.name} ${hijri} H (TA ${b.hijri_year})`;
}