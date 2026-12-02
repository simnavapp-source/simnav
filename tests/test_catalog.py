import tempfile
import unittest
from pathlib import Path

from simnav.charts.catalog import CatalogError, SourceCatalog, STATUSES
from simnav.charts.service import PROVIDER_CLASSES


CATALOG_PATH = Path(__file__).resolve().parent.parent / "catalog" / "sources.json"


class CatalogFileTest(unittest.TestCase):
    def test_catalog_file_loads_and_validates(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        data = catalog.load()
        self.assertGreaterEqual(len(data["countries"]), 2)

    def test_brazil_available_via_aisweb(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("SBGR")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "BR")
        self.assertEqual(entry["connector"], "aisweb")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_united_states_available_via_faa(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("KJFK")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "US")
        self.assertEqual(entry["connector"], "faa")
        self.assertEqual(entry["status"], "available")

    def test_france_available_via_sia(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("LFPG")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "FR")
        self.assertEqual(entry["connector"], "fr_sia")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_new_zealand_available_via_nz_aip(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("NZAA")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "NZ")
        self.assertEqual(entry["connector"], "nz_aip")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_austria_available_via_lo_austrocontrol(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("LOWW")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "AT")
        self.assertEqual(entry["connector"], "lo_austrocontrol")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_poland_available_via_ep_pansa(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("EPWA")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "PL")
        self.assertEqual(entry["connector"], "ep_pansa")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_portugal_available_via_lp_nav(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("LPPT")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "LP")
        self.assertEqual(entry["connector"], "lp_nav")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_belgium_luxembourg_available_via_eb_skeyes(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("EBBR")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "BE")
        self.assertEqual(entry["connector"], "eb_skeyes")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])
        # Luxembourg shares the same AIP package through the EB menu.
        self.assertEqual(catalog.for_icao("ELLX")["code"], "BE")

    def test_norway_available_via_en_avinor(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("ENGM")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "NO")
        self.assertEqual(entry["connector"], "en_avinor")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_finland_available_via_ef_ais(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("EFHK")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "FI")
        self.assertEqual(entry["connector"], "ef_ais")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_sweden_available_via_es_lfv(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("ESSA")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "SE")
        self.assertEqual(entry["connector"], "es_lfv")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_estonia_available_via_ee_eans(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("EETN")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "EE")
        self.assertEqual(entry["connector"], "ee_eans")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_czechia_available_via_cz_rlp(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("LKPR")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "CZ")
        self.assertEqual(entry["connector"], "cz_rlp")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_slovakia_available_via_sk_lps(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("LZIB")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "SK")
        self.assertEqual(entry["connector"], "sk_lps")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_latvia_available_via_lv_lgs(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("EVRA")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "LV")
        self.assertEqual(entry["connector"], "lv_lgs")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_hungary_available_via_hu_hc(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("LHBP")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "HU")
        self.assertEqual(entry["connector"], "hu_hc")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_kazakhstan_available_via_kz_ans(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("UAAA")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "KZ")
        self.assertEqual(entry["connector"], "kz_ans")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_georgia_available_via_ge_airnav(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("UGTB")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "GE")
        self.assertEqual(entry["connector"], "ge_airnav")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_bosnia_available_via_ba_bhansa(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("LQSA")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "BA")
        self.assertEqual(entry["connector"], "ba_bhansa")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_albania_available_via_al_albcontrol(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("LATI")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "AL")
        self.assertEqual(entry["connector"], "al_albcontrol")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_kuwait_available_via_kw_dgca(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("OKKK")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "OK")
        self.assertEqual(entry["connector"], "kw_dgca")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_hong_kong_available_via_hk_cad(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("VHHH")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "HK")
        self.assertEqual(entry["connector"], "hk_cad")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_kosovo_available_via_xk_kans(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("BKPR")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "XK")
        self.assertEqual(entry["connector"], "xk_kans")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_armenia_available_via_am_armats(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("UDYZ")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "AM")
        self.assertEqual(entry["connector"], "am_armats")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_iceland_available_via_is_avians(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("BIKF")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "IS")
        self.assertEqual(entry["connector"], "is_avians")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_serbia_available_via_rs_smatsa(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("LYBE")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "RS")
        self.assertEqual(entry["connector"], "rs_smatsa")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_montenegro_available_via_rs_smatsa(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("LYPG")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "ME")
        self.assertEqual(entry["connector"], "rs_smatsa")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_mongolia_available_via_mn_ais(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("ZMUB")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "MN")
        self.assertEqual(entry["connector"], "mn_ais")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_mauritius_available_via_mu_caa(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("FIMP")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "MU")
        self.assertEqual(entry["connector"], "mu_caa")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_dominican_republic_available_via_do_idac(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("MDSD")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "DO")
        self.assertEqual(entry["connector"], "do_idac")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_cuba_partial_via_cu_iacc(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("MUHA")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "CU")
        self.assertEqual(entry["connector"], "cu_iacc")
        self.assertEqual(entry["status"], "partial")
        self.assertFalse(entry["auth_required"])

    def test_south_sudan_partial_via_ss_scaa(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("HSSJ")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "SS")
        self.assertEqual(entry["connector"], "ss_scaa")
        self.assertEqual(entry["status"], "partial")
        self.assertFalse(entry["auth_required"])

    def test_libya_partial_via_ly_caa(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("HLLT")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "LY")
        self.assertEqual(entry["connector"], "ly_caa")
        self.assertEqual(entry["status"], "partial")
        self.assertFalse(entry["auth_required"])

    def test_vietnam_available_via_vn_vatm(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("VVNB")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "VN")
        self.assertEqual(entry["connector"], "vn_vatm")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_myanmar_unavailable_after_portal_change(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("VYYY")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "MM")
        self.assertEqual(entry["connector"], "none")
        self.assertEqual(entry["status"], "unavailable")
        self.assertFalse(entry["auth_required"])

    def test_asia_connectors_and_statuses(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        expected = {
            "VIDP": ("IN", "in_aai", "available", False),
            "VQPR": ("BT", "bt_doat", "partial", False),
            "VGHS": ("BD", "bd_caab", "partial", False),
            "OEJN": ("SA", "sa_sans", "available", False),
            "UCFM": ("KG", "kg_ansp", "available", False),
            "UTAA": ("TM", "tm_caica", "available", False),
            "OOMS": ("OM", "none", "cataloged", False),
            "ZBAA": ("CN", "none", "unavailable", True),
            "RJTT": ("JP", "none", "unavailable", True),
            "WIII": ("ID", "none", "unavailable", True),
            "RPLL": ("PH", "none", "unavailable", True),
            "VDPP": ("KH", "none", "unavailable", True),
            "VLOS": ("LA", "none", "unavailable", False),
            "ORBI": ("IQ", "none", "unavailable", False),
            "LLBG": ("IL", "none", "unavailable", True),
            "OIIE": ("IR", "none", "unavailable", False),
            "OPKC": ("PK", "none", "unavailable", False),
            "UTTT": ("UZ", "none", "unavailable", True),
            "OYYY": ("YE", "none", "unavailable", False),
            "OLBA": ("LB", "none", "unavailable", True),
        }
        for icao, (code, connector, status, auth) in expected.items():
            entry = catalog.for_icao(icao)
            self.assertIsNotNone(entry, icao)
            self.assertEqual(entry["code"], code, icao)
            self.assertEqual(entry["connector"], connector, icao)
            self.assertEqual(entry["status"], status, icao)
            self.assertEqual(bool(entry["auth_required"]), auth, icao)

    def test_bahamas_available_via_bs_bansa(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("MYNN")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "BS")
        self.assertEqual(entry["connector"], "bs_bansa")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_timor_leste_partial_via_tl_aactl(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("WPDL")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "TL")
        self.assertEqual(entry["connector"], "tl_aactl")
        self.assertEqual(entry["status"], "partial")
        self.assertFalse(entry["auth_required"])

    def test_afghanistan_partial_via_af_acaa(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("OAKB")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "AF")
        self.assertEqual(entry["connector"], "af_acaa")
        self.assertEqual(entry["status"], "partial")
        self.assertFalse(entry["auth_required"])

    def test_south_africa_available_via_fa_caa(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("FAOR")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "FA")
        self.assertEqual(entry["connector"], "fa_caa")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_africa_connectors_and_statuses(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        expected = {
            "DAAG": ("DZ", "dz_sia", "available", False),
            "DBBB": ("BJ", "asecna_aim", "available", False),
            "GVNP": ("CV", "cv_asa", "partial", False),
            "HLLT": ("LY", "ly_caa", "partial", False),
            "FIMP": ("MU", "mu_caa", "available", False),
            "FYWH": ("NA", "na_ncaa", "partial", False),
            "HRYR": ("RW", "rw_rac", "available", False),
            "HSSJ": ("SS", "ss_scaa", "partial", False),
            "FHSH": ("SH", "sh_atns", "available", False),
            "FAOR": ("FA", "fa_caa", "available", False),
            "FMEE": ("RE", "fr_sia", "available", False),
            "FMCZ": ("YT", "fr_sia", "available", False),
            "FMMI": ("MG", "asecna_aim", "available", False),
            "FMCH": ("KM", "asecna_aim", "available", False),
            "HSSS": ("SD", "none", "unavailable", False),
            "FNLU": ("AO", "none", "unavailable", False),
            "FBGR": ("BW", "none", "unavailable", True),
            "HKJK": ("KE", "none", "unavailable", True),
            "GMMN": ("MA", "none", "unavailable", True),
            "DTTA": ("TN", "none", "unavailable", False),
            "HTDA": ("TZ", "none", "unavailable", True),
            "DNMM": ("NG", "none", "unavailable", True),
            "HUEN": ("UG", "none", "unavailable", True),
            "FLLS": ("ZM", "none", "unavailable", False),
            "FQMA": ("MZ", "none", "unavailable", False),
        }
        for icao, (code, connector, status, auth) in expected.items():
            entry = catalog.for_icao(icao)
            self.assertIsNotNone(entry, icao)
            self.assertEqual(entry["code"], code, icao)
            self.assertEqual(entry["connector"], connector, icao)
            self.assertEqual(entry["status"], status, icao)
            self.assertEqual(bool(entry["auth_required"]), auth, icao)

    def test_africa_shared_prefix_attribution(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        expected = {
            "FMEE": "RE",
            "FMEP": "RE",
            "FMCZ": "YT",
            "FMCH": "KM",
            "FMMI": "MG",
            "FMMT": "MG",
            "HSSJ": "SS",
            "HSSS": "SD",
        }
        for icao, code in expected.items():
            entry = catalog.for_icao(icao)
            self.assertIsNotNone(entry, icao)
            self.assertEqual(entry["code"], code, icao)

    def test_africa_southern_lands_entry_closes_scope(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        codes = {entry["code"] for entry in catalog.countries()}
        self.assertIn("FA", codes)
        self.assertNotIn("ZA", codes)  # stale duplicate consolidated into FA
        self.assertIn("TF", codes)
        tf = catalog.for_icao("XXXX")  # never matched by ICAO prefix
        self.assertIsNone(tf)
        entry = next(e for e in catalog.countries() if e["code"] == "TF")
        self.assertEqual(entry["status"], "unavailable")
        self.assertEqual(entry["connector"], "none")
        self.assertEqual(entry["icao_prefixes"], [])

    def test_oceania_connectors_and_statuses(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        expected = {
            "YSSY": ("AU", "au_airservices", "available", False),
            "NZAA": ("NZ", "nz_aip", "available", False),
            "PGUM": ("GU", "faa", "available", False),
            "PGSN": ("MP", "faa", "available", False),
            "PTRO": ("PW", "faa", "available", False),
            "PTPN": ("FM", "faa", "available", False),
            "PKMJ": ("MH", "faa", "available", False),
            "PWAK": ("UM", "faa", "available", False),
            "NSTU": ("AS", "faa", "available", False),
            "NWWW": ("NC", "fr_sia", "available", False),
            "NTAA": ("PF", "fr_sia", "available", False),
            "NLWW": ("WF", "fr_sia", "available", False),
            "NVVV": ("VU", "vu_aip", "partial", False),
            "AYPY": ("PG", "none", "unavailable", False),
            "NFFN": ("FJ", "none", "unavailable", True),
            "AGGH": ("SB", "none", "unavailable", True),
            "NSFA": ("WS", "none", "unavailable", True),
            "NFTF": ("TO", "none", "unavailable", True),
            "NGTA": ("KI", "none", "unavailable", True),
            "NGFU": ("TV", "none", "unavailable", True),
            "ANYN": ("NR", "none", "unavailable", True),
            "NCRG": ("CK", "none", "unavailable", True),
            "NIUE": ("NU", "none", "unavailable", True),
        }
        for icao, (code, connector, status, auth) in expected.items():
            entry = catalog.for_icao(icao)
            self.assertIsNotNone(entry, icao)
            self.assertEqual(entry["code"], code, icao)
            self.assertEqual(entry["connector"], connector, icao)
            self.assertEqual(entry["status"], status, icao)
            self.assertEqual(bool(entry["auth_required"]), auth, icao)

    def test_oceania_shared_prefix_attribution(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        expected = {
            "PGUM": "GU",
            "PGUA": "GU",
            "PGRO": "MP",
            "PGSN": "MP",
            "PGWT": "MP",
            "PTRO": "PW",
            "PTPN": "FM",
            "PTKK": "FM",
            "PTSA": "FM",
            "PTYA": "FM",
            "NSFA": "WS",
            "NSFI": "WS",
            "NSMA": "WS",
            "NSAU": "WS",
            "NSTU": "AS",
            "NSAS": "AS",
            "NSFQ": "AS",
            "NFTF": "TO",
            "NFFN": "FJ",
            "NGTA": "KI",
            "NGFU": "TV",
            "PKMJ": "MH",
            "PWAK": "UM",
        }
        for icao, code in expected.items():
            entry = catalog.for_icao(icao)
            self.assertIsNotNone(entry, icao)
            self.assertEqual(entry["code"], code, icao)

    def test_oceania_scope_closes_with_heard_and_minor_islands(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        codes = {entry["code"] for entry in catalog.countries()}
        for code in (
            "AU", "NZ", "PG", "FJ", "SB", "VU", "WS", "TO", "KI", "TV",
            "NR", "PW", "FM", "MH", "CK", "NU", "TK", "AS", "GU", "MP",
            "NC", "PF", "WF", "PN", "HM", "UM",
        ):
            self.assertIn(code, codes)
        # Antarctica is kept as a global entry but is not part of the Oceania
        # regional count; CC/CX/IO belong to the Asia round and TF to Africa.
        self.assertIn("AQ", codes)
        self.assertIn("CC", codes)
        self.assertIn("CX", codes)
        self.assertIn("IO", codes)
        self.assertIn("TF", codes)

    def test_switzerland_unavailable_login_gated(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("LSZH")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "CH")
        self.assertEqual(entry["connector"], "none")
        self.assertEqual(entry["status"], "unavailable")
        self.assertTrue(entry["auth_required"])

    def test_ireland_available_on_public_eaip(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        entry = catalog.for_icao("EIDW")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["code"], "EI")
        self.assertEqual(entry["connector"], "ei_airnav")
        self.assertEqual(entry["status"], "available")
        self.assertFalse(entry["auth_required"])

    def test_crown_dependencies_available(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        for icao, code in (("EGJB", "GG"), ("EGJJ", "JE"), ("EGNS", "IM")):
            entry = catalog.for_icao(icao)
            self.assertIsNotNone(entry, icao)
            self.assertEqual(entry["code"], code, icao)
            self.assertEqual(entry["connector"], "uk_nats", icao)
            self.assertEqual(entry["status"], "available", icao)
            self.assertFalse(entry["auth_required"], icao)

    def test_naviair_territories_available(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        for icao, code in (("EKCH", "DK"), ("EKVG", "FO"), ("BGGH", "GL")):
            entry = catalog.for_icao(icao)
            self.assertIsNotNone(entry, icao)
            self.assertEqual(entry["code"], code, icao)
            self.assertEqual(entry["connector"], "dk_naviair", icao)
            self.assertEqual(entry["status"], "available", icao)
        self.assertFalse(catalog.for_icao("EKVG")["auth_required"])

    def test_balkan_status_split(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        expected = {
            "LBBG": ("BG", "none", "unavailable", True),
            "LDZA": ("HR", "none", "unavailable", True),
            "LJLJ": ("SI", "si_aim", "available", False),
            "LROP": ("RO", "ro_romatsa", "available", False),
            "EYVI": ("LT", "none", "cataloged", False),
            "LGAV": ("GR", "none", "cataloged", False),
        }
        for icao, (code, connector, status, auth) in expected.items():
            entry = catalog.for_icao(icao)
            self.assertIsNotNone(entry, icao)
            self.assertEqual(entry["code"], code, icao)
            self.assertEqual(entry["connector"], connector, icao)
            self.assertEqual(entry["status"], status, icao)
            self.assertEqual(bool(entry["auth_required"]), auth, icao)

    def test_unknown_country_returns_none(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        self.assertIsNone(catalog.for_icao("ZZZZ"))
        self.assertIsNone(catalog.for_icao(""))

    def test_connectors_exist(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        names = {cls.name for cls in PROVIDER_CLASSES}
        for entry in catalog.countries():
            if entry["connector"] == "none":
                continue
            self.assertIn(entry["connector"], names, entry["code"])

    def test_all_entries_have_required_metadata(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        required = (
            "code", "name", "authority", "portal", "connector",
            "auth_required", "restrictions", "update_cycle",
            "last_verified", "status",
        )
        for entry in catalog.countries():
            for field in required:
                self.assertIn(field, entry, f"{entry.get('code')}: missing {field}")
            self.assertIn(entry["status"], STATUSES)

    def test_summary_shape(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        summary = catalog.summary()
        self.assertIn("countries", summary)
        self.assertIn("statuses", summary)
        self.assertEqual(summary["version"], 1)

    def test_longest_prefix_country_attribution(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        expected = {
            "SAEZ": "AR", "SABE": "AR",
            "SCEL": "CL",
            "SKBO": "CO",
            "MMMX": "MX",
            "LEMD": "ES",
            "EDDF": "DE",
            "LSZH": "CH",
            "LFPG": "FR",
            "NZAA": "NZ",
            "LOWW": "AT",
            "EPWA": "PL",
            "EBBR": "BE",
            "ELLX": "BE",
            "ENGM": "NO",
            "EFHK": "FI",
            "ESSA": "SE",
            "EETN": "EE",
            "LKPR": "CZ",
            "LZIB": "SK",
            "EVRA": "LV",
            "LHBP": "HU",
            "UAAA": "KZ",
            "UGTB": "GE",
            "LQSA": "BA",
            "LATI": "AL",
            "OKKK": "OK",
            "VHHH": "HK",
            "BKPR": "XK",
            "UDYZ": "AM",
            "LBBG": "BG",
            "LDZA": "HR",
            "LJLJ": "SI",
            "LROP": "RO",
            "EYVI": "LT",
            "LGAV": "GR",
            "EKCH": "DK",
            "EHAM": "NL",
            "BIKF": "IS",
            "LPPT": "LP",
            "EIDW": "EI",
            "FAOR": "FA",
            "DAAG": "DZ",
            "DBBB": "BJ",
            "GVNP": "CV",
            "HLLT": "LY",
            "FIMP": "MU",
            "FYWH": "NA",
            "HRYR": "RW",
            "HSSJ": "SS",
            "FHSH": "SH",
            "FMEE": "RE",
            "FMCZ": "YT",
            "FMCH": "KM",
            "FMMI": "MG",
            "HSSS": "SD",
            "EGLL": "UK",
            "VECC": "IN",
            "RJTT": "JP",
            "CYYZ": "CA",
            "YSSY": "AU",
            "VTBS": "TH",
            "WSSS": "SG",
            "WIII": "ID",
            "SBGR": "BR",
            "KJFK": "US",
            "PHNL": "US",
        }
        for icao, code in expected.items():
            entry = catalog.for_icao(icao)
            self.assertIsNotNone(entry, icao)
            self.assertEqual(entry["code"], code, icao)

    def test_cataloged_entries_have_portal_and_no_connector(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        cataloged = [e for e in catalog.countries() if e["status"] == "cataloged"]
        # DE moved to available with de_dfs provider
        for entry in cataloged:
            self.assertEqual(entry["connector"], "none", entry["code"])
            self.assertTrue(entry["portal"].startswith("http"), entry["code"])

    def test_summary_counts_by_status(self):
        catalog = SourceCatalog(str(CATALOG_PATH))
        summary = catalog.summary()
        counts = summary["counts"]
        self.assertEqual(sum(counts.values()), len(summary["countries"]))
        self.assertGreaterEqual(counts.get("available", 0), 100)  # global mapping, now incl. FA/RE/YT
        self.assertGreaterEqual(counts.get("partial", 0), 15)  # CV, LY, NA, SS + monolithic PDFs
        self.assertGreaterEqual(counts.get("cataloged", 0), 3)  # public portals without an active connector
        self.assertGreaterEqual(counts.get("unavailable", 0), 10)  # login/WAF/offline portals


class CatalogValidationTest(unittest.TestCase):
    def test_missing_field_rejected(self):
        with self.assertRaises(CatalogError):
            SourceCatalog.validate({"countries": [{"code": "XX"}]})

    def test_invalid_status_rejected(self):
        entry = {
            "code": "XX", "name": "X", "authority": "A", "portal": "p",
            "connector": "c", "status": "wrong",
        }
        with self.assertRaises(CatalogError):
            SourceCatalog.validate({"countries": [entry]})

    def test_cataloged_status_accepted(self):
        entry = {
            "code": "XX", "name": "X", "authority": "A", "portal": "https://p",
            "connector": "none", "status": "cataloged",
        }
        SourceCatalog.validate({"countries": [entry]})
        self.assertIn("cataloged", STATUSES)

    def test_duplicate_code_rejected(self):
        entry = {
            "code": "XX", "name": "X", "authority": "A", "portal": "p",
            "connector": "c", "status": "not_verified",
        }
        with self.assertRaises(CatalogError):
            SourceCatalog.validate({"countries": [entry, dict(entry)]})

    def test_malformed_json_rejected(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            fh.write("{ not json")
        try:
            with self.assertRaises(CatalogError):
                SourceCatalog(fh.name).load()
        finally:
            Path(fh.name).unlink()

    def test_missing_file_returns_empty(self):
        catalog = SourceCatalog(str(Path(tempfile.gettempdir()) / "no-such-catalog.json"))
        self.assertEqual(catalog.countries(), [])


if __name__ == "__main__":
    unittest.main()
