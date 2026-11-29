/**
 * Lapisan tipis untuk target dinamis (T7).
 *
 * Aturan bisnis target ada di database (RPC + view + RLS). Berkas ini hanya
 * membungkus pemanggilan RPC dan menyeragamkan tipe/label status, JANGAN
 * menghitung target bulanan di sini — `target_monthly` dibaca dari
 * `v_monthly_report` (lihat `src/lib/laporan.ts`).
 *
 * RPC: `ajukan_target`, `ubah_target`, `setujui_target`, `tolak_target`,
 * `batalkan_target`, `ajukan_target_massal_alquran`, `riwayat_target`,
 * `target_info_konfirmasi`.
 */
import { supabase } from "./supabase";
import type { Domain } from "./roles";

export type TargetStatus = "diajukan" | "disetujui" | "ditolak" | "dibatalkan";
export type PeriodeTarget = "harian" | "bulanan";

export const STATUS_LABEL: Record<TargetStatus, string> = {
  diajukan: "Diajukan",
  disetujui: "Disetujui",
  ditolak: "Ditolak",
  dibatalkan: "Dibatalkan",
};

/** Kelas tampilan status; selalu disertai teks (jangan mengandalkan warna saja). */
export const STATUS_GAYA: Record<TargetStatus, string> = {
  diajukan: "bg-amber-100 text-amber-900",
  disetujui: "bg-emerald-50 text-emerald-800",
  ditolak: "bg-red-50 text-red-700",
  dibatalkan: "bg-gray-100 text-gray-600",
};

/** Satu baris tabel `targets` (baca langsung; SELECT terbuka untuk seluruh staf). */
export interface BarisTarget {
  id: string;
  domain: Domain;
  subject_id: string;
  student_id: string | null;
  halaqah_id: string | null;
  effective_month_id: string;
  amount: number | null;
  amount_period: PeriodeTarget;
  target_item_id: string | null;
  status: TargetStatus;
  proposed_by: string | null;
  approved_by: string | null;
  approved_at: string | null;
  rejected_by: string | null;
  rejected_at: string | null;
  alasan_tolak: string | null;
  note: string | null;
  created_at: string;
}

export interface InfoKonfirmasi {
  month_no: number;
  lewat: boolean;
  terkunci: boolean;
  perlu_konfirmasi: boolean;
}

/** Satu baris riwayat dari RPC `riwayat_target`. */
export interface RiwayatBaris {
  id: string;
  amount: number;
  amount_period: PeriodeTarget;
  status: TargetStatus;
  note: string | null;
  alasan_tolak: string | null;
  /** T7d [2/2]: pengenal paket (tiga bidang Al Qur'an berbagi satu). */
  pengajuan_id: string | null;
  /** T7d [2/2]: kode + nama bidang Al Qur'an (tilawah/tahfidz/kitabah); NULL utk domain lain. */
  bidang: string | null;
  bidang_nama: string | null;
  effective_month_id: string;
  bulan_berlaku: string;
  month_no: number;
  hijri_year: number;
  proposed_by: string | null;
  pengaju: string | null;
  approved_by: string | null;
  penyetuju: string | null;
  approved_at: string | null;
  rejected_by: string | null;
  penolak: string | null;
  rejected_at: string | null;
  created_at: string;
}

export interface HasilTarget {
  id?: string;
  status?: TargetStatus;
  effective_month_id?: string;
  menggantikan?: string;
  jumlah_santri?: number;
  changed?: boolean;
}

/**
 * Bulan lewat / terkunci perlu konfirmasi eksplisit, dan hanya Mudir/Admin yang
 * boleh melanjutkan (RPC `target_cek_konfirmasi` yang menolak).
 */
export async function infoKonfirmasi(
  domain: Domain,
  bulanId: string,
): Promise<InfoKonfirmasi | null> {
  const { data, error } = await supabase.rpc("target_info_konfirmasi", {
    p_domain: domain,
    p_month_id: bulanId,
  });
  if (error) throw new Error(error.message);
  return (data as unknown as InfoKonfirmasi) ?? null;
}

function kePesan(e: unknown, awalan: string): Error {
  return new Error(`${awalan}: ${e instanceof Error ? e.message : String(e)}`);
}

export async function ajukanTarget(p: {
  domain: Domain;
  subjectId: string;
  studentId?: string | null;
  halaqahId?: string | null;
  bulanId?: string | null;
  amount?: number | null;
  periode: PeriodeTarget;
  targetItemId?: string | null;
  note?: string | null;
  konfirmasi?: boolean;
}): Promise<HasilTarget> {
  const { data, error } = await supabase.rpc("ajukan_target", {
    p_domain: p.domain,
    p_subject_id: p.subjectId,
    p_student_id: p.studentId ?? null,
    p_halaqah_id: p.halaqahId ?? null,
    p_effective_month_id: p.bulanId ?? null,
    p_amount: p.amount ?? null,
    p_amount_period: p.periode,
    p_note: p.note ?? null,
    p_konfirmasi: p.konfirmasi ?? false,
    p_target_item_id: p.targetItemId ?? null,
  });
  if (error) throw kePesan(error, "Gagal mengajukan target");
  return (data as unknown as HasilTarget) ?? {};
}

/** Mengubah target = membuat baris baru; target lama tetap utuh (keputusan T7 3.2b). */
export async function ubahTarget(p: {
  targetLamaId: string;
  amount?: number | null;
  bulanId?: string | null;
  targetItemId?: string | null;
  note?: string | null;
  konfirmasi?: boolean;
}): Promise<HasilTarget> {
  const { data, error } = await supabase.rpc("ubah_target", {
    p_target_lama_id: p.targetLamaId,
    p_amount: p.amount ?? null,
    p_effective_month_id: p.bulanId ?? null,
    p_note: p.note ?? null,
    p_konfirmasi: p.konfirmasi ?? false,
    p_target_item_id: p.targetItemId ?? null,
  });
  if (error) throw kePesan(error, "Gagal mengubah target");
  return (data as unknown as HasilTarget) ?? {};
}

/** Target massal Al Qur'an: satu baris per santri anggota halaqah. */
export async function ajukanTargetMassalAlquran(p: {
  halaqahId: string;
  subjectId: string;
  bulanId?: string | null;
  amount: number;
  note?: string | null;
  konfirmasi?: boolean;
}): Promise<HasilTarget> {
  const { data, error } = await supabase.rpc("ajukan_target_massal_alquran", {
    p_halaqah_id: p.halaqahId,
    p_subject_id: p.subjectId,
    p_effective_month_id: p.bulanId ?? null,
    p_amount: p.amount,
    p_note: p.note ?? null,
    p_konfirmasi: p.konfirmasi ?? false,
  });
  if (error) throw kePesan(error, "Gagal mengajukan target massal");
  return (data as unknown as HasilTarget) ?? {};
}

export async function setujuiTarget(targetId: string, konfirmasi = false): Promise<HasilTarget> {
  const { data, error } = await supabase.rpc("setujui_target", {
    p_target_id: targetId,
    p_konfirmasi: konfirmasi,
  });
  if (error) throw kePesan(error, "Gagal menyetujui target");
  return (data as unknown as HasilTarget) ?? {};
}

/** Alasan penolakan WAJIB (dicek juga di database). */
export async function tolakTarget(
  targetId: string,
  alasan: string,
  konfirmasi = false,
): Promise<HasilTarget> {
  const { data, error } = await supabase.rpc("tolak_target", {
    p_target_id: targetId,
    p_alasan: alasan,
    p_konfirmasi: konfirmasi,
  });
  if (error) throw kePesan(error, "Gagal menolak target");
  return (data as unknown as HasilTarget) ?? {};
}

/** Bulk: setujui semua target menunggu untuk satu halaqah (opsional satu bulan). */
export async function setujuiTargetHalaqah(p: {
  halaqahId: string;
  bulanId?: string | null;
  konfirmasi?: boolean;
}): Promise<{ jumlah?: number }> {
  const { data, error } = await supabase.rpc("setujui_target_halaqah", {
    p_halaqah_id: p.halaqahId,
    p_effective_month_id: p.bulanId ?? null,
    p_konfirmasi: p.konfirmasi ?? false,
  });
  if (error) throw kePesan(error, "Gagal menyetujui target halaqah");
  return (data as unknown as { jumlah?: number }) ?? {};
}

/** Hanya pengaju, hanya status `diajukan`; target tidak dihapus. */
export async function batalkanTarget(targetId: string): Promise<HasilTarget> {
  const { data, error } = await supabase.rpc("batalkan_target", { p_target_id: targetId });
  if (error) throw kePesan(error, "Gagal membatalkan target");
  return (data as unknown as HasilTarget) ?? {};
}

export async function ambilRiwayat(
  subjectId: string,
  studentId?: string | null,
  halaqahId?: string | null,
): Promise<RiwayatBaris[]> {
  const { data, error } = await supabase.rpc("riwayat_target", {
    p_subject_id: subjectId,
    p_student_id: studentId ?? null,
    p_halaqah_id: halaqahId ?? null,
  });
  if (error) throw kePesan(error, "Gagal memuat riwayat target");
  return ((data as unknown as RiwayatBaris[]) ?? []) ?? [];
}

// ============================================================================
// T7d [2/2] PAKET target Al Qur'an. Aturan bisnis ada di RPC database; berkas ini
// hanya membungkus panggilan. Baca: `target_paket_matriks` (satu baris per santri).
// Tulis: RPC paket (ajukan/setujui/tolak/batal/massal/setujui semua).
// ============================================================================

/** Satu baris matriks target Al Qur'an = SATU SANTRI (tiga bidang digabung). */
export interface MatriksPaket {
  student_id: string;
  nis: string | null;
  nama: string;
  tilawah: number | null;
  tahfidz: number | null;
  kitabah: number | null;
  tilawah_menunggu: number | null;
  tahfidz_menunggu: number | null;
  kitabah_menunggu: number | null;
  /** Paket `diajukan` terbaru untuk santri ini; NULL bila tidak ada. */
  pengajuan_id: string | null;
  /** Bulan berlaku target terakhir, mis. "Rabiul Akhir 1447"; "" bila belum ada. */
  berlaku_mulai: string;
  /** "Menunggu" | "Disetujui" | "Belum ada target" — fakta dari database. */
  status: string;
  pengaju: string | null;
  penyetuju: string | null;
}

/** Subject Al Qur'an (Tilawah/Tahfidz/Kitabah) untuk keperluan riwayat. */
export interface BidangAlquran {
  id: string;
  code: string;
  name: string;
}

/** Baca matriks target satu halaqah untuk satu bulan (satu baris per santri). */
export async function ambilMatriksPaket(
  halaqahId: string,
  bulanId: string,
): Promise<MatriksPaket[]> {
  const { data, error } = await supabase.rpc("target_paket_matriks", {
    p_halaqah_id: halaqahId,
    p_effective_month_id: bulanId,
  });
  if (error) throw kePesan(error, "Gagal memuat target Al Qur'an");
  return ((data as unknown as MatriksPaket[]) ?? []) ?? [];
}

/** Bidang Al Qur'an aktif (Tilawah, Tahfidz, Kitabah), urut sort_order. */
export async function ambilBidangAlquran(): Promise<BidangAlquran[]> {
  const { data, error } = await supabase
    .from("subjects")
    .select("id, code, name, sort_order")
    .eq("domain", "alquran")
    .eq("is_active", true)
    .order("sort_order", { ascending: true });
  if (error) throw new Error(`Gagal memuat bidang Al Qur'an: ${error.message}`);
  return (data as unknown as BidangAlquran[]) ?? [];
}

/** Ajukan SATU paket (3 bidang; kosong = tidak berubah). Minimal satu bidang. */
export async function ajukanTargetPaket(p: {
  studentId: string;
  bulanId?: string | null;
  tilawah?: number | null;
  tahfidz?: number | null;
  kitabah?: number | null;
  konfirmasi?: boolean;
}): Promise<HasilTarget> {
  const { data, error } = await supabase.rpc("ajukan_target_paket", {
    p_student_id: p.studentId,
    p_effective_month_id: p.bulanId ?? null,
    p_tilawah: p.tilawah ?? null,
    p_tahfidz: p.tahfidz ?? null,
    p_kitabah: p.kitabah ?? null,
    p_konfirmasi: p.konfirmasi ?? false,
  });
  if (error) throw kePesan(error, "Gagal mengajukan paket target");
  return (data as unknown as HasilTarget) ?? {};
}

export async function setujuiPaket(pengajuanId: string, konfirmasi = false): Promise<HasilTarget> {
  const { data, error } = await supabase.rpc("setujui_paket", {
    p_pengajuan_id: pengajuanId,
    p_konfirmasi: konfirmasi,
  });
  if (error) throw kePesan(error, "Gagal menyetujui paket target");
  return (data as unknown as HasilTarget) ?? {};
}

/** Alasan penolakan WAJIB (dicek juga di database); alasan tampil ke pengaju. */
export async function tolakPaket(
  pengajuanId: string,
  alasan: string,
  konfirmasi = false,
): Promise<HasilTarget> {
  const { data, error } = await supabase.rpc("tolak_paket", {
    p_pengajuan_id: pengajuanId,
    p_alasan: alasan,
    p_konfirmasi: konfirmasi,
  });
  if (error) throw kePesan(error, "Gagal menolak paket target");
  return (data as unknown as HasilTarget) ?? {};
}

/** Hanya pengaju, hanya paket `diajukan`; target tidak dihapus. */
export async function batalkanPaket(pengajuanId: string): Promise<HasilTarget> {
  const { data, error } = await supabase.rpc("batalkan_paket", { p_pengajuan_id: pengajuanId });
  if (error) throw kePesan(error, "Gagal membatalkan paket target");
  return (data as unknown as HasilTarget) ?? {};
}

/** Massal: satu paket per santri anggota halaqah (bisa mengecualikan santri). */
export async function ajukanMassalPaketAlquran(p: {
  halaqahId: string;
  bulanId?: string | null;
  tilawah?: number | null;
  tahfidz?: number | null;
  kitabah?: number | null;
  keluarkan?: string[];
  konfirmasi?: boolean;
}): Promise<HasilTarget> {
  const { data, error } = await supabase.rpc("ajukan_target_massal_alquran_paket", {
    p_halaqah_id: p.halaqahId,
    p_effective_month_id: p.bulanId ?? null,
    p_tilawah: p.tilawah ?? null,
    p_tahfidz: p.tahfidz ?? null,
    p_kitabah: p.kitabah ?? null,
    p_keluarkan: p.keluarkan && p.keluarkan.length > 0 ? p.keluarkan : null,
    p_konfirmasi: p.konfirmasi ?? false,
  });
  if (error) throw kePesan(error, "Gagal mengajukan paket massal");
  return (data as unknown as HasilTarget) ?? {};
}

/** Setujui SEMUA paket menunggu untuk santri di satu halaqah (Masul Al Quran/Mudir/Admin). */
export async function setujuiSemuaAlquranHalaqah(p: {
  halaqahId: string;
  bulanId?: string | null;
  konfirmasi?: boolean;
}): Promise<{ jumlah_paket?: number }> {
  const { data, error } = await supabase.rpc("setujui_semua_alquran_halaqah", {
    p_halaqah_id: p.halaqahId,
    p_effective_month_id: p.bulanId ?? null,
    p_konfirmasi: p.konfirmasi ?? false,
  });
  if (error) throw kePesan(error, "Gagal menyetujui semua paket halaqah");
  return (data as unknown as { jumlah_paket?: number }) ?? {};
}
