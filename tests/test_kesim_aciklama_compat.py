from controllers.optimizasyon_controller import OptimizasyonController
from backend.algoritma import (
    duzenle_plist,
    grupla_kesimler,
    kesim_raporu_profil,
    operator_karti_olustur,
    optimize_kesim,
)
from backend.reports.txt.cutting_report import TxtCuttingReport
from backend.reports.txt.operator_card import TxtOperatorCard


def _sonuc_with_aciklama():
    return [
        {
            "cubuk_no": 1,
            "kesimler": [(2500, "P1", "ana kolon"), (2000, "P2", "kisa parca")],
            "kullanilan": 4505,
            "fire": 1495,
            "stok_boyu": 6000,
            "verimlilik": 75.1,
            "kalite": "S235JR",
        }
    ]


def _parcalar_data():
    return [
        {
            "poz": "P1",
            "cinsi": "IPE200",
            "uzunluk": 2500,
            "adet": 1,
            "kalite": "S235JR",
            "aciklama": "ana kolon",
        },
        {
            "poz": "P2",
            "cinsi": "IPE200",
            "uzunluk": 2000,
            "adet": 1,
            "kalite": "S235JR",
            "aciklama": "kisa parca",
        },
    ]


def test_optimize_kesim_preserves_optional_aciklama():
    sonuc = optimize_kesim(
        [(2500, 1, "P1", "ana kolon"), (2000, 1, "P2", "kisa parca")],
        6000,
        5,
    )

    kesimler = [kesim for cubuk in sonuc for kesim in cubuk["kesimler"]]

    assert (2500, "P1", "ana kolon") in kesimler
    assert (2000, "P2", "kisa parca") in kesimler


def test_duzenle_plist_groups_description_aware_cuts():
    plist = duzenle_plist(
        [(2500, "P1", "ana kolon"), (2500, "P1", "ana kolon"), (2000, "P2")]
    )

    assert (2500, 2, "P1", "ana kolon") in plist
    assert (2000, 1, "P2") in plist


def test_backend_reports_accept_three_field_cuts():
    sonuc = _sonuc_with_aciklama()
    parcalar = _parcalar_data()

    gruplar = grupla_kesimler(sonuc, parcalar)
    kesim_raporu = kesim_raporu_profil("IPE200", sonuc, parcalar, [], 5, {"proje_ismi": "Test"})
    operator_karti = operator_karti_olustur(
        {"IPE200": sonuc},
        {"IPE200": 6000},
        5,
        parcalar,
        {"proje_ismi": "Test"},
    )

    assert "ana kolon" in gruplar[0][1]
    assert "ana kolon" in kesim_raporu
    assert "ana kolon" in operator_karti


def test_txt_reports_accept_three_field_cuts():
    sonuc = _sonuc_with_aciklama()
    proje = {"proje_ismi": "Test"}

    cutting_report = TxtCuttingReport().render({"IPE200": sonuc}, {"IPE200": 6000}, 5, proje)
    operator_card = TxtOperatorCard().render("IPE200", sonuc, 6000, proje)

    assert "2500mm" in cutting_report
    assert "P1" in cutting_report
    assert "2500mm" in operator_card
    assert "P1" in operator_card


def test_controller_keeps_aciklama_in_stock_placements():
    data = {
        "stok": [
            {
                "cinsi": "IPE200",
                "stok_boyu": 6000,
                "adet": 1,
                "kalite": "S235JR",
                "fiyat_m": 0,
                "tarih": "01.01.2026",
            }
        ],
        "parcalar": [
            {
                "poz": "P1",
                "cinsi": "IPE200",
                "uzunluk": 2500,
                "adet": 1,
                "kalite": "S235JR",
                "aciklama": "ana kolon",
            }
        ],
        "proje": {"proje_ismi": "Test"},
    }
    controller = OptimizasyonController(data)

    yeni_sonuclar, hata = controller.optimize(
        {"IPE200": {"S235JR": {"stok_list": [(6000, 1)], "std_boy": 6000}}},
        fire_payi=5,
        min_fire=0,
        strateji="buyuk_once",
    )

    assert hata is None
    assert yeni_sonuclar["IPE200"][0]["kesimler"] == [(2500, "P1", "ana kolon")]
