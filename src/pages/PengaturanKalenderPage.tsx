import { useEffect, useMemo, useRef, useState } from "react";
import { Navigate, useNavigate, useParams } from "react-router-dom";
import TabDomain from "../components/TabDomain";
import KalenderList from "../components/KalenderList";
import DialogHariEfektif from "../components/DialogHariEfektif";
import DialogKunciBulan from "../components/DialogKunciBulan";
import DialogGantiBulanBerjalan from "../components/DialogGantiBulanBerjalan";
import { useAuth } from "../lib/auth-context";
import {
  DOMAIN_LABEL,
  DOMAIN_URUT,
  bolehBukaKunci,
  bolehGantiBulanBerjalan,
  domainKalenderUntuk,
  type Domain,
} from "../lib/roles";
import { bulanUnik, type BarisKalender, type MatriksKalender } from "../lib/kalender";
import { labelBulan } from "../lib/bulan";
import { supabase } from "../lib/supabase";
import type { BulanData } from "../components/PemilihTahunBulan";

function adalahDomain(v: string | undefined): v is Domain {
  return !!v && (DOMAIN_URUT as string[]).includes(v);
}

/** Halaman Pengaturan kalender (T8a [2b-1]): Hari Efektif, keterangan, kunci, bulan berjalan. */
export default function PengaturanKalenderPage() {
  const { profile } = useAuth();
  const { domain } = useParams();
  const navigate = useNavigate();
  const [matriks, setMatriks] = useState<BarisKalender[]>([]);
  const [bulanBerjalanId, setBulanBerjalanId] = useState<string | null>(null);
  const [memuat, setMemuat] = useState(true);
  const [galat, setGalat] = useState<string | null>(null);
  const [pesan, setPesan] = useState<string | null>(null);
  const [versi, setVersi] = useState(0);
  const urutan = useRef(0);

  const [editBaris, setEditBaris] = useState<BarisKalender | null>(null);
  const [kunciAksi, setKunciAksi] = useState<{ baris: BarisKalender; aksi: "kunci" | "buka" } | null>(null);
  const [dialogGanti, setDialogGanti] = useState(false);

  const boleh = profile ? domainKalenderUntuk(profile.role) : [];
  const aktif: Domain = adalahDomain(domain) && boleh.includes(domain) ? domain : boleh[0] ?? "alquran";
  const penuh = profile ? bolehGantiBulanBerjalan(profile.role) : false;
  const bukaKunci = profile ? bolehBukaKunci(profile.role) : false;

  useEffect(() => {
    if (!profile || boleh.length === 0) return;
    const no = ++urutan.current;
    let hidup = true;
    setMemuat(true);
    setGalat(null);
    void (async () => {
      try {
        const { data, error } = await supabase.rpc("kalender_matriks");
        if (no !== urutan.current) return;
        if (error) throw new Error(error.message);
        const hasil = (data ?? {}) as MatriksKalender;
        if (!hasil.boleh) throw new Error("Anda tidak memiliki hak membuka halaman ini.");
        if (!hidup) return;
        setMatriks(hasil.matriks ?? []);
        setBulanBerjalanId(hasil.bulan_berjalan ?? null);
      } catch (e) {
        if (hidup) setGalat(e instanceof Error ? e.message : String(e));
      } finally {
        if (hidup && no === urutan.current) setMemuat(false);
      }
    })();
    return () => {
      hidup = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [aktif, versi, profile]);

  const barisDomain = useMemo(
    () =>
      matriks
        .filter((b) => b.domain === aktif)
        .sort((a, b) => a.tahun - b.tahun || a.month_no - b.month_no),
    [matriks, aktif],
  );

  const bulanPilihan: BulanData[] = useMemo(() => bulanUnik(matriks).filter((b) => b.month_no > 0), [matriks]);

  if (!profile) return null;
  if (boleh.length === 0) return <Navigate to="/" replace />;
  if (domain !== undefined && domain !== aktif) {
    return <Navigate to={`/pengaturan/kalender/${aktif}`} replace />;
  }
  if (domain === undefined) {
    return <Navigate to={`/pengaturan/kalender/${aktif}`} replace />;
  }

  const berjalanRow = matriks.find((b) => b.bulan === bulanBerjalanId);
  const labelBerjalan = berjalanRow
    ? labelBulan({
        id: berjalanRow.bulan,
        name: berjalanRow.nama,
        month_no: berjalanRow.month_no,
        hijri_year: berjalanRow.tahun,
      })
    : "belum diatur";

  function muatUlang() {
    setVersi((v) => v + 1);
  }

  function selesai(tutup: () => void, teks: string) {
    tutup();
    setPesan(teks);
    muatUlang();
  }

  return (
    <div className="space-y-4">
      <TabDomain
        dasar="/pengaturan/kalender"
        aktif={aktif}
        semua={boleh}
        label="Pilih domain pengaturan kalender"
        idPanel="isi-kalender"
      />
      <div>
        <h1 className="text-xl font-bold text-gray-900">Pengaturan kalender - {DOMAIN_LABEL[aktif]}</h1>
        <p className="mt-1 text-sm text-gray-700">
          Isi Hari Efektif dan keterangan per bulan, lalu kunci bulan setelah kehadirannya lengkap.
        </p>
      </div>

      <section
        aria-label="Bulan berjalan"
        className="rounded-xl bg-white p-4 ring-1 ring-sky-200 sm:flex sm:items-center sm:justify-between sm:gap-4"
      >
        <div className="min-w-0">
          <p className="text-xs font-semibold uppercase tracking-wide text-sky-800">
            Bulan berjalan (global, semua domain)
          </p>
          <p className="mt-1 break-words text-lg font-bold text-gray-900">{labelBerjalan}</p>
          <p className="mt-1 text-xs text-gray-600">
            Menjadi pilihan default di Capaian/Input/Target dan batas kotak “Data belum lengkap”.
          </p>
        </div>
        {penuh && (
          <button
            type="button"
            onClick={() => setDialogGanti(true)}
            className="mt-3 min-h-[44px] rounded-lg bg-kusafa px-3 py-2 text-sm font-medium text-white hover:bg-kusafa/90 sm:mt-0"
          >
            Ganti bulan berjalan
          </button>
        )}
      </section>

      {pesan && (
        <p role="status" className="rounded-lg bg-emerald-50 px-3 py-2 text-sm text-emerald-800 ring-1 ring-emerald-200">
          {pesan}
        </p>
      )}
      {galat && (
        <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-800 ring-1 ring-red-200">
          {galat}
        </p>
      )}
      {memuat && !galat ? (
        <p className="rounded-xl bg-white p-4 text-sm text-gray-600 ring-1 ring-black/5">Memuat kalender…</p>
      ) : (
        <div id="isi-kalender" role="tabpanel" aria-label={`Pengaturan kalender ${DOMAIN_LABEL[aktif]}`}>
          <KalenderList
            baris={barisDomain}
            domain={aktif}
            bolehBukaKunci={bukaKunci}
            onUbah={setEditBaris}
            onKunci={(b) => setKunciAksi({ baris: b, aksi: "kunci" })}
            onBuka={(b) => setKunciAksi({ baris: b, aksi: "buka" })}
          />
        </div>
      )}

      {editBaris && (
        <DialogHariEfektif
          baris={editBaris}
          domain={aktif}
          onBatal={() => setEditBaris(null)}
          onTersimpan={(teks) => selesai(() => setEditBaris(null), teks)}
        />
      )}
      {kunciAksi && (
        <DialogKunciBulan
          aksi={kunciAksi.aksi}
          bulanId={kunciAksi.baris.bulan}
          label={labelBulan({
            id: kunciAksi.baris.bulan,
            name: kunciAksi.baris.nama,
            month_no: kunciAksi.baris.month_no,
            hijri_year: kunciAksi.baris.tahun,
          })}
          domain={aktif}
          jumlahBelumLengkap={kunciAksi.baris.jumlah_belum_lengkap}
          onBatal={() => setKunciAksi(null)}
          onSelesai={(teks) => selesai(() => setKunciAksi(null), teks)}
        />
      )}
      {dialogGanti && bulanPilihan.length > 0 && (
        <DialogGantiBulanBerjalan
          bulan={bulanPilihan}
          aktifId={bulanBerjalanId ?? ""}
          domain={aktif}
          onBatal={() => setDialogGanti(false)}
          onTersimpan={(_id, label) =>
            selesai(() => {
              setDialogGanti(false);
              setBulanBerjalanId(_id);
              void navigate(`/pengaturan/kalender/${aktif}`);
            }, `Bulan berjalan diganti ke ${label}.`)
          }
        />
      )}
    </div>
  );
}
