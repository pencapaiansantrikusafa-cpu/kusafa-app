import { useEffect, type ReactNode } from "react";
import { createPortal } from "react-dom";

/**
 * Kerangka bersama untuk SEMUA dialog/modal aplikasi.
 *
 * Mengapa memakai portal ke <body>:
 * isi halaman dibungkus `<div className="isolate">` di AppLayout. `isolate`
 * membentuk stacking context baru, sehingga `z-50` di dalamnya TIDAK bisa
 * menimpa bilah menu bawah (`z-30`) yang berada di konteks akar. Akibatnya
 * tombol dialog tertutup bilah menu di HP. Portal mengeluarkan dialog dari
 * konteks itu: `z-50` kembali berlaku terhadap seluruh halaman.
 *
 * Tata letak: panel = flex kolom; isi bisa digulir; footer aksi tetap terlihat
 * (tidak ikut tergulir) dan memperhitungkan safe-area perangkat.
 *
 * Lapisan: dialog z-50, panel dropdown z-60 (LAPISAN_DROPDOWN) — jadi dropdown
 * di dalam dialog tetap tampil di atas dialog.
 */
export type LebarDialog = "md" | "lg" | "xl" | "2xl";

const LEBAR: Record<LebarDialog, string> = {
  md: "sm:max-w-md",
  lg: "sm:max-w-lg",
  xl: "sm:max-w-xl",
  "2xl": "sm:max-w-2xl",
};

interface Props {
  /** id elemen judul (untuk aria-labelledby). Kosongkan bila memakai ariaLabel. */
  labelId?: string;
  /** Dipakai bila judul tidak memakai id (mis. aria-label langsung). */
  label?: string;
  children: ReactNode;
  /** Baris tombol aksi; selalu terlihat di bawah, tidak ikut tergulir. */
  footer?: ReactNode;
  lebar?: LebarDialog;
  /** Bila diisi, mengetuk latar gelap menutup dialog. */
  onTutupLatar?: () => void;
}

export default function DialogDasar({
  labelId,
  label,
  children,
  footer,
  lebar = "lg",
  onTutupLatar,
}: Props) {
  // Cegah halaman di belakang ikut bergulir selama dialog terbuka.
  useEffect(() => {
    const sebelumnya = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = sebelumnya;
    };
  }, []);

  return createPortal(
    <div
      className="fixed inset-0 z-50 flex items-end bg-black/40 sm:items-center sm:justify-center"
      role="presentation"
      onClick={onTutupLatar}
    >
      <div
        role="dialog"
        aria-modal="true"
        {...(labelId ? { "aria-labelledby": labelId } : { "aria-label": label })}
        onClick={(e) => e.stopPropagation()}
        className={
          "flex max-h-[calc(100dvh_-_env(safe-area-inset-bottom))] w-full flex-col " +
          "rounded-t-2xl bg-white shadow-xl sm:max-h-[90vh] sm:rounded-2xl " +
          LEBAR[lebar]
        }
      >
        <div className="min-h-0 flex-1 overflow-y-auto p-4">{children}</div>
        {footer && (
          <div data-dialog-aksi className="shrink-0 border-t border-black/5 bg-white px-4 pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] sm:pb-4">
            <div className="flex flex-wrap justify-end gap-2">{footer}</div>
          </div>
        )}
      </div>
    </div>,
    document.body,
  );
}
