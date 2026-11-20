import asyncio
import unittest

from simnav.charts import ChartService
from simnav.charts.base import extract_runway
from simnav.charts.chartfox_auth import ChartFoxAuth, pkce_pair
from simnav.charts.providers.aisweb import AISWebProvider
from simnav.charts.providers.aim_sg import AimSgProvider
from simnav.charts.providers.aim_th import AimThProvider
from simnav.charts.providers.anac_ar import AnacArProvider, parse_index
from simnav.charts.providers.au_airservices import (
    AuAirservicesProvider,
    parse_cycles,
    parse_ersa_index,
    select_cycle,
)
from simnav.charts.providers.chartfox import ChartFoxProvider
from simnav.charts.providers.chile_dgac import ChileDgacProvider, parse_index as parse_cl_index
from simnav.charts.providers.co_aerocivil import CoAerocivilProvider
from simnav.charts.providers.co_aerocivil import (
    parse_ad_page as parse_co_page,
    parse_menu as parse_co_menu,
)
from simnav.charts.providers.eaip import parse_ad_page
from simnav.charts.providers.ep_pansa import (
    EpPansaProvider,
    classify_description as classify_pl_description,
    parse_ad_page as parse_pl_ad_page,
    parse_icaos as parse_pl_icaos,
    parse_issue as parse_pl_issue,
    parse_offline_url as parse_pl_offline_url,
)
from simnav.charts.providers.es_enaire import EsEnaireProvider, parse_index as parse_es_index
from simnav.charts.providers.fa_caa import (
    FaCaaProvider,
    classify_description as classify_fa,
    parse_page as parse_fa_page,
    pretty_name as fa_pretty_name,
    runway_of as fa_runway_of,
)
from simnav.charts.providers.faa import FAAProvider, parse_metafile
from simnav.charts.providers.lp_nav import (
    LpNavProvider,
    classify_lp,
    parse_ad_page as parse_lp_ad_page,
)
from simnav.charts.providers.eb_skeyes import (
    EbSkeyesProvider,
    classify_token as classify_eb,
    parse_ad_page as parse_eb_ad_page,
)
from simnav.charts.providers.en_avinor import (
    EnAvinorProvider,
    classify_en,
    parse_ad_page as parse_en_ad_page,
    runway_of as en_runway_of,
)
from simnav.charts.providers.ef_ais import (
    EfAisProvider,
    classify_name as classify_ef,
    parse_ad_page as parse_ef_ad_page,
    runway_from_name as ef_runway,
)
from simnav.charts.providers.es_lfv import (
    EsLfvProvider,
    classify as classify_se,
    parse_ad_page as parse_se_ad_page,
    parse_menu as parse_se_menu,
    runway_from as se_runway,
)
from simnav.charts.providers.ee_eans import EeEansProvider, EDITION_RE as EE_EDITION_RE
from simnav.charts.providers.cz_rlp import CzRlpProvider
from simnav.charts.providers.sk_lps import SkLpsProvider, EDITION_RE as SK_EDITION_RE
from simnav.charts.providers.lv_lgs import LvLgsProvider, EDITION_RE as LV_EDITION_RE
from simnav.charts.providers.hu_hc import HuHcProvider, classify_name as HU_classify
from simnav.charts.providers.kz_ans import KzAnsProvider
from simnav.charts.providers.ge_airnav import GeAirnavProvider
from simnav.charts.providers.ba_bhansa import BaBhansaProvider
from simnav.charts.providers.al_albcontrol import AlAlbcontrolProvider
from simnav.charts.providers.kw_dgca import KwDgcaProvider
from simnav.charts.providers.fr_sia import (
    FrSiaProvider,
    classify_fr,
    parse_ad_page as parse_fr_ad_page,
    parse_home as parse_fr_home,
    runway_from_name as fr_runway_from_name,
)
from simnav.charts.providers.hk_cad import HkCadProvider
from simnav.charts.providers.xk_kans import XkKansProvider
from simnav.charts.providers.am_armats import AmArmatsProvider
from simnav.charts.providers.is_avians import IsAviansProvider
from simnav.charts.providers.rs_smatsa import RsSmatsaProvider
from simnav.charts.providers.mn_ais import MnAisProvider
from simnav.charts.providers.dk_naviair import DkNaviairProvider
from simnav.charts.providers.in_aai import (
    InAaiProvider,
    classify_in,
    parse_chart_page,
    parse_menu,
    runway_from_name,
    select_root,
)
from simnav.charts.providers.lo_austrocontrol import (
    LoAustrocontrolProvider,
    classify_description as classify_lo_description,
    classify_section as classify_lo_section,
    parse_chart_page as parse_lo_chart_page,
    parse_cycle as parse_lo_cycle,
)
from simnav.charts.providers.nz_aip import (
    NzAipProvider,
    classify_section as classify_nz_section,
    parse_category as parse_nz_category,
)
from simnav.charts.providers.uk_nats import (
    UkNatsProvider,
    classify_uk,
    parse_publications,
    parse_uk_ad_page,
    runway_from_title,
    select_publication,
)

HTML = """<html><body>
<hr id="cartas">
<h4 class="heading-primary">Cartas (3)</h4>
<h4>ADC</h4>
<ul class="list">
<li><i title="Uso" class="fas"></i> <a target="_blank" href="https://aisweb.decea.gov.br/download/?arquivo=de0b4a8e-6ed9&amp;apikey=1587263166">SBGR ADC</a></li>
</ul>
<hr class="dashed">
<h4>IAC</h4>
<ul class="list">
<li><a href="https://aisweb.decea.gov.br/download/?arquivo=99f0a802&amp;apikey=1587263166">ILS M RWY 28R</a></li>
<li><a href="https://aisweb.decea.gov.br/download/?arquivo=e793dae6&amp;apikey=1587263166"><b>ILS N</b> CAT I &amp; II OR LOC N RWY 10L</a></li>
</ul>
<h4>NotAChartType</h4>
<ul><li><a href="https://example.com/foo">Ignored</a></li></ul>
</body></html>"""


class ChartsTest(unittest.TestCase):
    def test_aisweb_parse(self):
        charts = AISWebProvider.parse(HTML, "SBGR")
        self.assertEqual(len(charts), 3)
        self.assertEqual({c.type for c in charts}, {"ADC", "IAC"})
        names = [c.name for c in charts]
        self.assertIn("ILS N CAT I & II OR LOC N RWY 10L", names)
        for chart in charts:
            self.assertIn("&apikey=", chart.url)
            self.assertNotIn("&amp;", chart.url)
            self.assertEqual(chart.source, "aisweb")

    def test_aisweb_restrict(self):
        provider = AISWebProvider({"restrict_to": ["S"]})
        self.assertTrue(provider.supports("SBGR"))
        self.assertFalse(provider.supports("KJFK"))
        open_provider = AISWebProvider({"restrict_to": []})
        self.assertTrue(open_provider.supports("KJFK"))

    def test_proxy_allowlist(self):
        config = {
            "charts": {
                "aisweb": {"enabled": True},
                "proxy": {"enabled": True, "allow": ["aisweb.decea.gov.br"]},
            }
        }
        service = ChartService(config)
        self.assertTrue(service.url_allowed("https://aisweb.decea.gov.br/download/?arquivo=x"))
        self.assertTrue(service.url_allowed("https://sub.aisweb.decea.gov.br/x"))
        self.assertFalse(service.url_allowed("https://evil.example.com/x"))
        self.assertFalse(service.url_allowed("ftp://aisweb.decea.gov.br/x"))

    def test_proxy_host_headers(self):
        config = {
            "charts": {
                "proxy": {
                    "enabled": True,
                    "allow": ["www.aip.net.nz"],
                    "headers": {"www.aip.net.nz": {"Cookie": "disclaimer=1"}},
                }
            }
        }
        service = ChartService(config)
        self.assertEqual(
            service.headers_for("https://www.aip.net.nz/assets/AIP/x.pdf"),
            {"Cookie": "disclaimer=1"},
        )
        self.assertEqual(service.headers_for("https://evil.example.com/a.pdf"), {})

    def test_provider_status(self):
        service = ChartService({"charts": {"aisweb": {"enabled": True}, "chartfox": {"enabled": True, "token": ""}}})
        status = {p["name"]: p for p in service.provider_status()}
        self.assertTrue(status["aisweb"]["available"])
        self.assertFalse(status["chartfox"]["available"])

    def test_extract_runway(self):
        self.assertEqual(extract_runway("ILS M RWY 28R"), "28R")
        self.assertEqual(extract_runway("3ARR 10R"), "10R")
        self.assertEqual(extract_runway("RNAV CGO 4B RWY 28L"), "28L")
        self.assertEqual(extract_runway("RNP S RWY 10L (AR)"), "10L")
        self.assertEqual(extract_runway("DEP 09R"), "09R")
        # multi-runway / generic charts fall back to the category level
        self.assertEqual(extract_runway("AD 2 SBGR A"), "")
        self.assertEqual(extract_runway("SBGR PDC 1"), "")
        self.assertEqual(extract_runway("RWY 10R/10L/28L/28R"), "")
        self.assertEqual(extract_runway("OMNI 10L/10R 28L/28R"), "")


METAFILE = """<?xml version="1.0" encoding="utf-8" standalone="yes"?>
<digital_tpp cycle="2611" from_edate="0901Z  10/29/26" to_edate="0901Z  11/26/26">
  <state_code ID="NY" state_fullname="NEW YORK">
    <city_name ID="NEW YORK" volume="NE-3">
      <airport_name ID="JFK" military="N" apt_ident="JFK" icao_ident="KJFK" alnum="1">
        <record>
          <chart_code>APD</chart_code>
          <chart_name>AIRPORT DIAGRAM</chart_name>
          <pdf_name>00609AD.PDF</pdf_name>
        </record>
        <record>
          <chart_code>IAP</chart_code>
          <chart_name>ILS OR LOC RWY 04L</chart_name>
          <pdf_name>00604IL4L.PDF</pdf_name>
        </record>
        <record>
          <chart_code>DP</chart_code>
          <chart_name>KENNEDY ONE</chart_name>
          <pdf_name>00609KEN.PDF</pdf_name>
        </record>
        <record>
          <chart_code>STAR</chart_code>
          <chart_name>CAMRN FOUR</chart_name>
          <pdf_name>00609CAM.PDF</pdf_name>
        </record>
      </airport_name>
    </city_name>
  </state_code>
</digital_tpp>"""


class FAATest(unittest.TestCase):
    def test_parse_metafile(self):
        index = parse_metafile(METAFILE)
        self.assertIn("KJFK", index)
        records = index["KJFK"]
        self.assertEqual(len(records), 4)
        by_type = {r["type"] for r in records}
        self.assertEqual(by_type, {"ADC", "IAC", "SID", "STAR"})
        iap = next(r for r in records if r["code"] == "IAP")
        self.assertEqual(iap["pdf"], "00604IL4L.PDF")

    def test_supports(self):
        provider = FAAProvider({"restrict_to": ["K", "P"]})
        self.assertTrue(provider.supports("KJFK"))
        self.assertTrue(provider.supports("PHNL"))
        self.assertFalse(provider.supports("SBGR"))
        self.assertFalse(provider.supports("EGLL"))


def _fake_bundle_pages(count):
    async def _count(client, url):
        return count

    return _count


class InAaiTest(unittest.TestCase):
    HOME = """<html><body>
      <a href="https://aim-india.aai.aero/eaip/eaip-v2-10-2026/index-en-GB.html">
        eAIP India AMDT 10/2026 (Effective Date: 29 OCT 2026)</a>
      <a href="/eaip/eaip-v2-09-2026/index-en-GB.html">
        eAIP India AMDT 09/2026 (Effective Date: 01 OCT 2026)</a>
    </body></html>"""
    MENU = """<html><body>
      <a href='IN-AD 2.1VAAU-en-GB.html' id='AD 2.1VAAU' title='VAAU'>VAAU/Aurangabad</a>
      <a href='IN-AD 2.1VABB-en-GB.html' id='AD 2.1VABB' title='VABB'>VABB/Mumbai</a>
    </body></html>"""
    AD_PAGE = """<html><body>
      <div>data</div>
      <IFRAME src='AD 2.1VABB_BChart.html' name='IncludeFile'></IFRAME>
      <IFRAME src='AD 2.1VABB_TChart.html' name='IncludeFile2'></IFRAME>
    </body></html>"""
    BCHART = """<html><body><table>
      <TR><td></td><td><A href='VABB-ADC.pdf'>VABB-ADC.pdf</A></td></TR>
      <TR><td></td><td><A href='VABB-PDC-APRON-A.pdf'>VABB-PDC-APRON-A.pdf</A></td></TR>
      <TR><td></td><td><A href='VABB-ILS-RWY-09.pdf'>VABB-ILS-RWY-09.pdf</A></td></TR>
      <TR><td></td><td><A href='VABB-RNP-Y-RWY-14.pdf'>VABB-RNP-Y-RWY-14.pdf</A></td></TR>
      <TR><td></td><td><A href='VABB-PB-RWY-09-27-14-32-V1-V3.pdf'>VB V consistent</A></td></TR>
      <TR><td></td><td><A href='VABB-AOCTA-RWY-09.pdf'>VABB-AOCTA-RWY-09.pdf</A></td></TR>
    </table></body></html>"""

    def test_select_root_prefers_past(self):
        self.assertEqual(
            select_root(self.HOME, "2026-10-19"),
            "/eaip/eaip-v2-09-2026/index-en-GB.html",
        )
        self.assertEqual(
            select_root(self.HOME, "2026-11-01"),
            "/eaip/eaip-v2-10-2026/index-en-GB.html",
        )

    def test_parse_menu(self):
        menu = parse_menu(self.MENU)
        self.assertEqual(menu["VAAU"], "IN-AD 2.1VAAU-en-GB.html")
        self.assertEqual(menu["VABB"], "IN-AD 2.1VABB-en-GB.html")

    def test_classify_in(self):
        self.assertEqual(classify_in("VABB-ADC.pdf"), "ADC")
        self.assertEqual(classify_in("VABB-PDC-APRON-A.pdf"), "PDC")
        self.assertEqual(classify_in("VABB-PB-RWY-09-C10.pdf"), "PDC")
        self.assertEqual(classify_in("VABB-GMC-APRON-V.pdf"), "AGMC")
        self.assertEqual(classify_in("VABB-AOCTA-RWY-09.pdf"), "AOC")
        self.assertEqual(classify_in("VABB-ILS-RWY-09.pdf"), "IAC")
        self.assertEqual(classify_in("VABB-RNP-Y-RWY-14.pdf"), "IAC")
        self.assertEqual(classify_in("VABB-VOR-RWY-27.pdf"), "IAC")
        self.assertEqual(classify_in("VABB-STOP BARS.pdf"), "OTHER")

    def test_runway_from_name(self):
        self.assertEqual(runway_from_name("VABB-ILS-RWY-09.pdf"), "09")
        self.assertEqual(runway_from_name("VABB-RNP-Y-RWY-14.pdf"), "14")
        self.assertEqual(runway_from_name("VABB-PB-RWY-09-27-14-32-V1.pdf"), "")
        self.assertEqual(runway_from_name("VABB-ADC.pdf"), "")

    def test_parse_chart_page(self):
        charts = parse_chart_page(
            self.BCHART, "https://aim-india.aai.aero/eaip/x/AD 2.1VABB_BChart.html",
            "in_aai", "VABB",
        )
        by_name = {c.name: c for c in charts}
        self.assertIn("ILS RWY 09", by_name)
        ils = by_name["ILS RWY 09"]
        self.assertEqual(ils.type, "IAC")
        self.assertEqual(ils.runway, "09")
        self.assertEqual(
            ils.url,
            "https://aim-india.aai.aero/eaip/x/VABB-ILS-RWY-09.pdf",
        )

    def test_fetch_uses_stub_client(self):
        calls = {"home": 0, "menu": 0, "ad": 0, "list": 0}

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if url.endswith("/"):
                    calls["home"] += 1
                    return StubResponse(InAaiTest.HOME)
                if "Menu-en-GB" in url:
                    calls["menu"] += 1
                    return StubResponse(InAaiTest.MENU)
                if "BChart" in url:
                    calls["list"] += 1
                    return StubResponse(InAaiTest.BCHART)
                if "TChart" in url:
                    calls["list"] += 1
                    return StubResponse("")
                calls["ad"] += 1
                return StubResponse(InAaiTest.AD_PAGE)

        provider = InAaiProvider({})
        charts = asyncio.run(provider.fetch(StubClient(), "VABB"))
        self.assertTrue(charts)
        self.assertEqual({c.source for c in charts}, {"in_aai"})
        self.assertIn("IAC", {c.type for c in charts})
        self.assertEqual(calls["home"], 1)
        asyncio.run(provider.fetch(StubClient(), "VABB"))
        self.assertEqual(calls["home"], 1)
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "EGLL")), [])

    def test_supports(self):
        provider = InAaiProvider({})
        self.assertTrue(provider.supports("VABB"))
        self.assertTrue(provider.supports("VIDP"))
        self.assertFalse(provider.supports("EGLL"))
        self.assertFalse(provider.supports("SBGR"))


class FrSiaTest(unittest.TestCase):
    SITEMAP = """<html><body>
      <a href="https://www.sia.aviation-civile.gouv.fr/documents/htmlshow?f=dvd/eAIP_01_OCT_2026/FRANCE/home.html">eAIP FRANCE</a>
      <a href="https://www.sia.aviation-civile.gouv.fr/documents/htmlshow?f=dvd/eAIP_01_OCT_2026/CAR-SAM-NAM/home.html">eAIP CAR SAM NAM</a>
    </body></html>"""
    AD_PAGE = """<html><body><div id="x"><div class="Figure">
      <div class="graphic-box"><a href="Cartes/LFPG/AD_2_LFPG_ADC_01.pdf">AD_2_LFPG_ADC_01</a></div>
      <div class="graphic-box"><a href="Cartes/LFPG/AD_2_LFPG_IAC_RWY08L_FNA_ILS_CAT123_LOC.pdf">AD_2_LFPG_IAC_RWY08L_FNA_ILS_CAT123_LOC</a></div>
      <div class="graphic-box"><a href="Cartes/LFPG/AD_2_LFPG_IAC_RWY_EAST_INA_RNAV_OKIPA_01.pdf">AD_2_LFPG_IAC_RWY_EAST_INA_RNAV_OKIPA_01</a></div>
      <div class="graphic-box"><a href="Cartes/LFPG/AD_2_LFPG_SID_RWY08L-08R-09L-09R_RNAV_INSTR_01.pdf">AD_2_LFPG_SID_RWY08L-08R-09L-09R_RNAV_INSTR_01</a></div>
      <div class="graphic-box"><a href="Cartes/LFPG/AD_2_LFPG_PATC_RWY08L.pdf">AD_2_LFPG_PATC_RWY08L</a></div>
      <div class="graphic-box"><a href="Cartes/LFPG/AD_2_LFPG_GMC_01.pdf">AD_2_LFPG_GMC_01</a></div>
      <div class="graphic-box"><a href="Cartes/LFPG/AD_2_LFPG_DATA_SID_RWY08L-08R_RNAV_CODE_01.pdf">data table</a></div>
      <div class="graphic-box"><a href="Cartes/LFPG/AD_2_LFPG_DATA_01.pdf">data table</a></div>
    </div></div></body></html>"""

    def test_parse_home(self):
        self.assertEqual(
            parse_fr_home(self.SITEMAP), "eAIP_01_OCT_2026|2026-10-01"
        )
        self.assertIsNone(parse_fr_home("<html>no home here</html>"))

    def test_classify_fr(self):
        self.assertEqual(classify_fr("AD_2_LFPG_ADC_01.pdf"), "ADC")
        self.assertEqual(classify_fr("AD_2_LFPG_GMC_01.pdf"), "AGMC")
        self.assertEqual(classify_fr("AD_2_LFPG_AMG_01.pdf"), "AGMC")
        self.assertEqual(classify_fr("AD_2_LFPG_PATC_RWY08L.pdf"), "PDC")
        self.assertEqual(classify_fr("AD_2_LFPG_AOC_RWY08L-26R.pdf"), "AOC")
        self.assertEqual(classify_fr("AD_2_LFPG_SID_RWY08L_RNAV.pdf"), "SID")
        self.assertEqual(classify_fr("AD_2_LFPG_STAR_RWY08L_RNAV.pdf"), "STAR")
        self.assertEqual(classify_fr("AD_2_LFPG_IAC_RWY08L_FNA_ILS.pdf"), "IAC")
        self.assertEqual(classify_fr("AD_2_LFPG_MIA_TEXT_01.pdf"), "OTHER")

    def test_runway_from_name(self):
        self.assertEqual(fr_runway_from_name("AD_2_LFPG_IAC_RWY08L_FNA.pdf"), "08L")
        self.assertEqual(fr_runway_from_name("AD_2_LFPG_PATC_RWY26R.pdf"), "26R")
        self.assertEqual(
            fr_runway_from_name("AD_2_LFPG_SID_RWY08L-08R-09L-09R_RNAV.pdf"), ""
        )
        self.assertEqual(
            fr_runway_from_name("AD_2_LFLL_IAC_RWY17L_17R_INA_RNAV.pdf"), ""
        )
        self.assertEqual(fr_runway_from_name("AD_2_LFPG_ADC_01.pdf"), "")

    def test_parse_ad_page_filters_data_and_builds_types(self):
        charts = parse_fr_ad_page(self.AD_PAGE, "LFPG")
        names = {c.name for c in charts}
        self.assertNotIn("DATA SID RWY08L-08R RNAV CODE 01", names)
        self.assertNotIn("DATA 01", names)
        by_name = {c.name: c for c in charts}
        self.assertEqual(by_name["ADC 01"].type, "ADC")
        self.assertEqual(by_name["IAC RWY08L FNA ILS CAT123 LOC"].runway, "08L")
        self.assertEqual(by_name["PATC RWY08L"].type, "PDC")
        self.assertEqual(by_name["GMC 01"].type, "AGMC")

    def test_fetch_uses_stub_client(self):
        calls = {"sitemap": 0, "ad": 0}

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if "plandesite" in url:
                    calls["sitemap"] += 1
                    return StubResponse(FrSiaTest.SITEMAP)
                calls["ad"] += 1
                return StubResponse(FrSiaTest.AD_PAGE)

        provider = FrSiaProvider({})
        charts = asyncio.run(provider.fetch(StubClient(), "LFPG"))
        self.assertTrue(charts)
        self.assertEqual({c.source for c in charts}, {"fr_sia"})
        self.assertTrue(all(c.url.startswith("https://") for c in charts))
        self.assertIn("IAC", {c.type for c in charts})
        self.assertEqual(calls["sitemap"], 1)
        asyncio.run(provider.fetch(StubClient(), "LFPG"))
        self.assertEqual(calls["sitemap"], 1)
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "EGLL")), [])

    def test_supports(self):
        provider = FrSiaProvider({})
        self.assertTrue(provider.supports("LFPG"))
        self.assertTrue(provider.supports("LFLL"))
        self.assertFalse(provider.supports("EGLL"))
        self.assertFalse(provider.supports("SBGR"))


class NzAipTest(unittest.TestCase):
    CATEGORY = """<html><body>
      <a href="/assets/AIP/Aerodrome-Charts/Wellington-NZWN/NZWN_51.1_51.2.pdf">ADC</a>
      <a href="/assets/AIP/Aerodrome-Charts/Wellington-NZWN/NZWN_33.01_33.02.pdf">STAR</a>
      <a href="/assets/AIP/Aerodrome-Charts/Wellington-NZWN/NZWN_62.01_62.02.pdf">SID</a>
      <a href="/assets/AIP/Aerodrome-Charts/Queenstown-NZQN/NZQN_45.1_45.2.pdf">IAC</a>
      <a href="/assets/AIP/Aerodrome-Charts/Queenstown-NZQN/NZQN_53.1_53.2.pdf">AGMC</a>
      <a href="/assets/AIP/Aerodrome-Charts/Queenstown-NZQN/NZQN_61.1.pdf">Route</a>
      <a href="/assets/AIP/Aerodromes-AD1/AERODROMES/NZAA_AD2.pdf">AD2 text</a>
    </body></html>"""

    def test_classify_section(self):
        self.assertEqual(classify_nz_section("51"), "ADC")
        self.assertEqual(classify_nz_section("33"), "STAR")
        self.assertEqual(classify_nz_section("62"), "SID")
        self.assertEqual(classify_nz_section("41"), "IAC")
        self.assertEqual(classify_nz_section("43"), "IAC")
        self.assertEqual(classify_nz_section("45"), "IAC")
        self.assertEqual(classify_nz_section("53"), "AGMC")
        self.assertEqual(classify_nz_section("31"), "OTHER")
        self.assertEqual(classify_nz_section("99"), "OTHER")

    def test_parse_category_indexes_by_icao(self):
        index = parse_nz_category(self.CATEGORY)
        self.assertEqual(len(index["NZWN"]), 3)
        self.assertEqual(len(index["NZQN"]), 3)
        # The textual AD 2 document is not an aerodrome chart and is skipped.
        self.assertNotIn("NZAA", index)

    def test_fetch_uses_stub_client(self):
        calls = {"category": 0}

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                calls["category"] += 1
                return StubResponse(NzAipTest.CATEGORY)

        provider = NzAipProvider({})
        charts = asyncio.run(provider.fetch(StubClient(), "NZWN"))
        self.assertTrue(charts)
        self.assertEqual({c.source for c in charts}, {"nz_aip"})
        self.assertTrue(all(c.url.startswith("https://") for c in charts))
        types = {c.type for c in charts}
        self.assertIn("ADC", types)
        self.assertIn("STAR", types)
        self.assertIn("SID", types)
        by_type = {c.type: c for c in charts}
        self.assertEqual(by_type["ADC"].pages, 2)
        self.assertEqual(by_type["ADC"].name, "Aerodrome Chart (NZWN AD 2 - 51.1/51.2)")
        self.assertEqual(calls["category"], 1)
        asyncio.run(provider.fetch(StubClient(), "NZWN"))
        self.assertEqual(calls["category"], 1)
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "EGLL")), [])

    def test_supports(self):
        provider = NzAipProvider({})
        self.assertTrue(provider.supports("NZAA"))
        self.assertTrue(provider.supports("NZQN"))
        self.assertFalse(provider.supports("EGLL"))
        self.assertFalse(provider.supports("SBGR"))


class LoAustrocontrolTest(unittest.TestCase):
    ROOT = """<html><body><table>
      <tr class=future><td>29 OCT 2026</td><td>29 OCT 2026</td>
        <td><a href="./lo/261029/index.htm">future</a></td></tr>
      <tr class=current><td>02 OCT 2026</td><td>28 OCT 2026</td>
        <td><a href="./lo/261002/index.htm">current</a></td></tr>
      <tr class=future><td>26 NOV 2026</td><td>UFN</td>
        <td><a href="./lo/261126/index.htm">future</a></td></tr>
    </table></body></html>"""
    AD_PAGE = """<html><body><TABLE><TBODY>
      <TR class="odd"><TD><A href="Charts/LOWW/LO_AD_2_LOWW_1-1_en.pdf">LOWW AD 2 MAP 1-1</A></TD>
        <TD>Flugplatzkarte - ICAO<BR/><I>Aerodrome Chart - ICAO</I></TD></TR>
      <TR class="even"><TD><A href="Charts/LOWW/LO_AD_2_LOWW_9-1-1_en.pdf">LOWW AD 2 MAP 9-1-1</A></TD>
        <TD><I>Standard Departure Chart - Instrument (SID) - ICAO (RWY 11)</I></TD></TR>
      <TR class="odd"><TD><A href="Charts/LOWW/LO_AD_2_LOWW_11-1_en.pdf">LOWW AD 2 MAP 11-1</A></TD>
        <TD><I>Standard Arrival Chart - Instrument (STAR) - ICAO</I></TD></TR>
      <TR class="even"><TD><A href="Charts/LOWW/LO_AD_2_LOWW_13-1-1_en.pdf">LOWW AD 2 MAP 13-1-1</A></TD>
        <TD><I>Instrument Approach Chart - ICAO (ILS or LOC RWY 11)</I></TD></TR>
      <TR class="odd"><TD><A href="Charts/MILITARY_LOXZ/LO_AD_2_LOXZ_1-1_en.pdf">LOXZ AD 2 MAP 1-1</A></TD>
        <TD>Flugplatzkarte<BR/><I>Aerodrome Chart</I></TD></TR>
    </TBODY></TABLE></body></html>"""

    def test_parse_cycle_prefers_current(self):
        self.assertEqual(parse_lo_cycle(self.ROOT), "261002")
        self.assertIsNone(parse_lo_cycle("<html>nothing</html>"))

    def test_classify_section(self):
        self.assertEqual(classify_lo_section("1"), "ADC")
        self.assertEqual(classify_lo_section("2"), "PDC")
        self.assertEqual(classify_lo_section("3"), "AGMC")
        self.assertEqual(classify_lo_section("4"), "AOC")
        self.assertEqual(classify_lo_section("5"), "AOC")
        self.assertEqual(classify_lo_section("9"), "SID")
        self.assertEqual(classify_lo_section("11"), "STAR")
        self.assertEqual(classify_lo_section("13"), "IAC")
        self.assertEqual(classify_lo_section("14"), "VAC")
        self.assertEqual(classify_lo_section("6"), "OTHER")
        self.assertEqual(classify_lo_section("99"), "OTHER")

    def test_classify_description_fallback(self):
        self.assertEqual(classify_lo_description("Aerodrome Chart - ICAO"), "ADC")
        self.assertEqual(
            classify_lo_description("Instrument Approach Chart - ICAO"), "IAC"
        )
        self.assertEqual(classify_lo_description(""), "OTHER")

    def test_parse_chart_page(self):
        charts = parse_lo_chart_page(self.AD_PAGE, "https://x/lo/261002/ad_2_loww.htm", "LOWW")
        by_id = {c.id: c for c in charts}
        self.assertEqual(by_id["LO_AD_2_LOWW_1-1_en.pdf"].type, "ADC")
        self.assertEqual(
            by_id["LO_AD_2_LOWW_1-1_en.pdf"].name, "Aerodrome Chart - ICAO"
        )
        self.assertEqual(by_id["LO_AD_2_LOWW_9-1-1_en.pdf"].type, "SID")
        self.assertEqual(by_id["LO_AD_2_LOWW_11-1_en.pdf"].type, "STAR")
        self.assertEqual(by_id["LO_AD_2_LOWW_13-1-1_en.pdf"].type, "IAC")
        # Military folder differs from the ICAO but the PDF still resolves.
        self.assertEqual(by_id["LO_AD_2_LOXZ_1-1_en.pdf"].type, "ADC")
        self.assertTrue(
            all(c.url.startswith("https://x/lo/261002/Charts/") for c in charts)
        )

    def test_fetch_uses_stub_client(self):
        calls = {"root": 0, "page": 0}

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if url.endswith("/"):
                    calls["root"] += 1
                    return StubResponse(LoAustrocontrolTest.ROOT)
                calls["page"] += 1
                return StubResponse(LoAustrocontrolTest.AD_PAGE)

        provider = LoAustrocontrolProvider({})
        charts = asyncio.run(provider.fetch(StubClient(), "LOWW"))
        self.assertTrue(charts)
        self.assertEqual({c.source for c in charts}, {"lo_austrocontrol"})
        self.assertTrue(all(c.url.startswith("https://eaip.austrocontrol.at/") for c in charts))
        self.assertIn("IAC", {c.type for c in charts})
        self.assertEqual(calls["root"], 1)
        asyncio.run(provider.fetch(StubClient(), "LOWW"))
        self.assertEqual(calls["root"], 1)
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "EGLL")), [])

    def test_supports(self):
        provider = LoAustrocontrolProvider({})
        self.assertTrue(provider.supports("LOWW"))
        self.assertTrue(provider.supports("LOXZ"))
        self.assertFalse(provider.supports("EGLL"))
        self.assertFalse(provider.supports("SBGR"))


class EpPansaTest(unittest.TestCase):
    PUBLICATIONS = """<html><body>
      <a href="docs.pansa.pl/ais/eaipifr/default_offline_2026-10-01.html">eAIP IFR</a>
      <a href="docs.pansa.pl/ais/eaipvfr/default_offline_2026-10-01.html">eAIP VFR</a>
      <a href="docs.pansa.pl/ais/eaipmil/default_offline_2026-10-01.html">MIL eAIP</a>
    </body></html>"""
    OFFLINE = """<html><body><table>
      <tr class="odd-row"><td><a href="AIRAC AMDT 10-26_2026_10_01\\index-v2.html">01 OCT 2026</a></td>
        <td>03 SEP 2026</td><td>AIRAC AMDT IFR 10/26</td></tr>
    </table></body></html>"""
    DATASOURCE = """var x = [
      {"parent": "AD 2en-GB", "id": "AD 2 EPWAen-GB", "href": "AD 2 EPWA 1-en-GB.html"},
      {"parent": "AD 2en-GB", "id": "AD 2 EPKKen-GB", "href": "AD 2 EPKK 1-en-GB.html"},
      {"parent": "AD 2en-GB", "id": "AD 2 EPGDen-GB", "href": "AD 2 EPGD 1-en-GB.html"}
    ];"""
    AD_PAGE = """<html><body><TABLE>
      <TR id="AD 2 EPKK 2_AD_2_EPKK_2-1">
        <TD><span>EPKK -</span> AERODROME CHART - ICAO</TD>
        <TD><A href="../documents/Root_WePub/AIP IFR/AD/EPKK/02/AD_2_EPKK_2-1.pdf">D</A></TD>
      </TR>
      <TR id="AD 2 EPKK 08_AD_2_EPKK_08-1">
        <TD>EPKK - STANDARD DEPARTURE CHART - INSTRUMENT (SID) - ICAO (RNAV RWY 07)</TD>
        <TD><A href="../documents/Root_WePub/AIP IFR/AD/EPKK/08/AD_2_EPKK_08-1.pdf">D</A></TD>
      </TR>
      <TR id="AD 2 EPKK 10_AD_2_EPKK_10-1">
        <TD>EPKK - STANDARD ARRIVAL CHART - INSTRUMENT (STAR) - ICAO (RNAV RWY 25)</TD>
        <TD><A href="../documents/Root_WePub/AIP IFR/AD/EPKK/10/AD_2_EPKK_10-1.pdf">D</A></TD>
      </TR>
      <TR id="AD 2 EPKK 12_AD_2_EPKK_12-1">
        <TD>INSTRUMENT APPROACH CHART - ICAO (ILS or LOC) RWY 25 (CAT A,B,C,D)</TD>
        <TD><A href="../documents/Root_WePub/AIP IFR/AD/EPKK/12/AD_2_EPKK_12-1.pdf">D</A></TD>
      </TR>
      <TR id="AD 2 EPKK 13_AD_2_EPKK_13-1">
        <TD>EPKK - VISUAL OPERATION CHART</TD>
        <TD><A href="../documents/Root_WePub/AIP IFR/AD/EPKK/13/AD_2_EPKK_13-1.pdf">D</A></TD>
      </TR>
    </TABLE></body></html>"""

    def test_parse_offline_url(self):
        self.assertEqual(
            parse_pl_offline_url(self.PUBLICATIONS),
            "https://docs.pansa.pl/ais/eaipifr/default_offline_2026-10-01.html",
        )
        self.assertIsNone(parse_pl_offline_url("<html>nothing</html>"))

    def test_parse_issue(self):
        self.assertEqual(parse_pl_issue(self.OFFLINE), "AIRAC AMDT 10-26_2026_10_01")
        self.assertIsNone(parse_pl_issue("<html>nothing</html>"))

    def test_parse_icaos(self):
        self.assertEqual(parse_pl_icaos(self.DATASOURCE), ["EPGD", "EPKK", "EPWA"])
        self.assertEqual(parse_pl_icaos(""), [])

    def test_classify_description(self):
        self.assertEqual(classify_pl_description("AERODROME CHART - ICAO"), "ADC")
        self.assertEqual(
            classify_pl_description(
                "STANDARD DEPARTURE CHART - INSTRUMENT (SID) - ICAO (RNAV RWY 07)"
            ),
            "SID",
        )
        self.assertEqual(
            classify_pl_description("STANDARD ARRIVAL CHART - INSTRUMENT (STAR) - ICAO"),
            "STAR",
        )
        self.assertEqual(
            classify_pl_description("INSTRUMENT APPROACH CHART - ICAO (ILS or LOC)"),
            "IAC",
        )
        self.assertEqual(classify_pl_description("AIRCRAFT PARKING CHART - ICAO"), "PDC")
        self.assertEqual(classify_pl_description("VISUAL OPERATION CHART"), "VAC")
        self.assertEqual(
            classify_pl_description("PRECISION APPROACH TERRAIN CHART - ICAO"), "OTHER"
        )
        self.assertEqual(classify_pl_description(""), "OTHER")

    def test_parse_ad_page(self):
        url = "https://docs.pansa.pl/ais/eaipifr/AIRAC%20AMDT%2010-26_2026_10_01/eAIP/AD 2 EPKK 1-en-GB.html"
        charts = parse_pl_ad_page(self.AD_PAGE, url, "EPKK")
        by_id = {c.id: c for c in charts}
        self.assertEqual(by_id["AD_2_EPKK_2-1.pdf"].type, "ADC")
        self.assertEqual(by_id["AD_2_EPKK_2-1.pdf"].name, "AERODROME CHART - ICAO")
        self.assertEqual(by_id["AD_2_EPKK_08-1.pdf"].type, "SID")
        self.assertEqual(by_id["AD_2_EPKK_10-1.pdf"].type, "STAR")
        self.assertEqual(by_id["AD_2_EPKK_12-1.pdf"].type, "IAC")
        self.assertEqual(by_id["AD_2_EPKK_13-1.pdf"].type, "VAC")
        self.assertTrue(
            all(
                c.url.startswith(
                    "https://docs.pansa.pl/ais/eaipifr/AIRAC%20AMDT%2010-26_2026_10_01/"
                    "documents/Root_WePub/"
                )
                for c in charts
            )
        )

    def test_fetch_uses_stub_client(self):
        calls = {"publications": 0, "offline": 0, "datasource": 0, "page": 0}

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if url.endswith("/publications/aip-poland/"):
                    calls["publications"] += 1
                    return StubResponse(EpPansaTest.PUBLICATIONS)
                if url.endswith("default_offline_2026-10-01.html"):
                    calls["offline"] += 1
                    return StubResponse(EpPansaTest.OFFLINE)
                if url.endswith("datasource.js"):
                    calls["datasource"] += 1
                    return StubResponse(EpPansaTest.DATASOURCE)
                calls["page"] += 1
                return StubResponse(EpPansaTest.AD_PAGE)

        provider = EpPansaProvider({})
        charts = asyncio.run(provider.fetch(StubClient(), "EPKK"))
        self.assertTrue(charts)
        self.assertEqual({c.source for c in charts}, {"ep_pansa"})
        self.assertTrue(all(c.url.startswith("https://docs.pansa.pl/") for c in charts))
        self.assertEqual(
            {"ADC", "SID", "STAR", "IAC", "VAC"}, {c.type for c in charts}
        )
        self.assertEqual(calls["publications"], 1)
        self.assertEqual(calls["offline"], 1)
        # The dataset is cached between calls.
        asyncio.run(provider.fetch(StubClient(), "EPKK"))
        self.assertEqual(calls["publications"], 1)
        self.assertEqual(calls["offline"], 1)
        # An airport outside the cycle's menu returns nothing.
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "EGLL")), [])

    def test_supports(self):
        provider = EpPansaProvider({})
        self.assertTrue(provider.supports("EPWA"))
        self.assertTrue(provider.supports("EPKK"))
        self.assertFalse(provider.supports("LOWW"))
        self.assertFalse(provider.supports("SBGR"))


class AnacArTest(unittest.TestCase):
    HTML = """<html><body><table>
<tr>
  <td class="col-xs-9">SAEZ-AD-2.0&nbsp;Aer&oacute;dromos - Datos del AD</td>
  <td class="col-xs-3 text-right">   <a href="/descarga/aip-aaa111">D</a></td>
</tr>
<tr>
  <td class="col-xs-9">SAEZ-AD-2.A Cartas relativas al aer&oacute;dromo -
      Plano de aer&oacute;dromo/helipuerto - OACI</td>
  <td class="col-xs-3 text-right">   <a href="/descarga/aip-bbb222" target="_blank">D</a></td>
</tr>
<tr>
  <td class="col-xs-9">SAEZ-AD-2.M Cartas relativas al aer&oacute;dromo -
      Carta de aproximaci&oacute;n por instrumentos - OACI</td>
  <td class="col-xs-3 text-right">   <a href="/descarga/aip-ccc333">D</a></td>
</tr>
<tr>
  <td class="col-xs-9">SABE-AD-2.F Cartas relativas al aer&oacute;dromo -
      Carta de aproximaci&oacute;n visual - OACI</td>
  <td class="col-xs-3 text-right">   <a href="/descarga/aip-ddd444">D</a></td>
</tr>
<tr>
  <td class="col-xs-9">SAEZ-AD-1.1 Generalidades</td>
  <td class="col-xs-3 text-right">   <a href="/descarga/aip-eee555">D</a></td>
</tr>
</table></body></html>"""

    def test_parse_index(self):
        index = parse_index(self.HTML)
        self.assertEqual(set(index), {"SAEZ", "SABE"})
        saez = {item["type"]: item for item in index["SAEZ"]}
        self.assertEqual(set(saez), {"ADC", "IAC"})
        self.assertEqual(saez["ADC"]["id"], "bbb222")
        self.assertEqual(saez["ADC"]["url"], "https://ais.anac.gob.ar/descarga/aip-bbb222")
        self.assertEqual(
            saez["ADC"]["name"], "AD-2.A Plano de aeródromo/helipuerto - OACI"
        )
        self.assertEqual(
            saez["IAC"]["name"], "AD-2.M Carta de aproximación por instrumentos - OACI"
        )
        self.assertEqual(index["SABE"][0]["type"], "VAC")

    def test_supports(self):
        provider = AnacArProvider({})
        self.assertTrue(provider.supports("SAEZ"))
        self.assertTrue(provider.supports("SABE"))
        self.assertFalse(provider.supports("SBGR"))
        self.assertFalse(provider.supports("KJFK"))

    def test_fetch_uses_stub_client_and_caches(self):
        calls = {"n": 0}

        class StubResponse:
            status_code = 200
            text = self.HTML
            content = b"%PDF-1.4"

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                calls["n"] += 1
                return StubResponse()

        provider = AnacArProvider({})
        # Simulate the IAC section being a 3-page bundle without needing a real PDF.
        provider._bundle_page_count = _fake_bundle_pages(3)
        charts = asyncio.run(provider.fetch(StubClient(), "SAEZ"))
        by_type = {}
        for c in charts:
            by_type.setdefault(c.type, []).append(c)
        self.assertEqual(set(by_type), {"ADC", "IAC"})
        self.assertEqual(len(by_type["ADC"]), 1)
        self.assertEqual(by_type["ADC"][0].pages, 1)
        self.assertEqual(len(by_type["IAC"]), 1)
        self.assertEqual(by_type["IAC"][0].pages, 3)
        self.assertTrue(all(c.source == "anac_ar" for c in charts))
        asyncio.run(provider.fetch(StubClient(), "SAEZ"))
        self.assertEqual(calls["n"], 1)
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "SBGR")), [])

    def test_explode_bundle(self):
        from simnav.charts.service import _explode
        from simnav.charts.base import Chart

        bundle = Chart(
            id="m1", name="AD-2.M Aproximación", type="IAC",
            url="https://x/aip-m1", source="anac_ar", pages=2,
        )
        expanded = _explode(bundle)
        self.assertEqual(len(expanded), 2)
        self.assertEqual([c.page for c in expanded], [1, 2])
        self.assertTrue(all("pág." in c.name for c in expanded))
        single = Chart(id="a", name="AD", type="ADC", url="u", source="s")
        self.assertEqual(len(_explode(single)), 1)


class AimSgTest(unittest.TestCase):
    AD_URL = "https://aim-sg.caas.gov.sg/aim-content/uploads/aip/15-OCT-2026/AIP/2026-09-03-000000/html/eAIP/SG-AD-2-WSSS-en-GB.html"
    AD_PAGE = """<html><body><table>
<tr id="1">
  <td>Aerodrome Chart - ICAO</td>
  <td>AD-2-WSSS-ADC-1<div><div class="Figure">
    <a href="../../pdf/SG-AD-2-WSSS-AD-2-WSSS-ADC-1.pdf">PDF</a>
  </div></div></td>
</tr>
<tr id="2">
  <td>Instrument Approach Chart - ICAO - RWY 20R - ICH ILS/DME</td>
  <td>AD-2-WSSS-IAC-5<div><a href="../../pdf/old/SG-AD-2-WSSS-AD-2-WSSS-IAC-5.pdf">old</a></div>
    <div><a href="../../pdf/SG-AD-2-WSSS-AD-2-WSSS-IAC-5.pdf">PDF</a></div></td>
</tr>
<tr id="3">
  <td>Standard Departure Chart - ICAO - RWY 02L - ICW ILS/DME</td>
  <td>AD-2-WSSS-SID-1<div><a href="../../pdf/SG-AD-2-WSSS-AD-2-WSSS-SID-1-to-1.1.pdf">PDF</a></div></td>
</tr>
<tr id="4">
  <td>Precision Approach Terrain Chart - ICAO</td>
  <td>AD-2-WSSS-PATC-1<div><a href="../../pdf/SG-AD-2-WSSS-AD-2-WSSS-PATC-1.pdf">PDF</a></div></td>
</tr>
</table></body></html>"""
    INDEX_PAGE = '<html><a href="/aim-content/uploads/aip/15-OCT-2026/AIP/2026-09-03-000000/html/index-en-GB.html">AIP</a></html>'

    def test_parse_ad_page(self):
        charts = parse_ad_page(self.AD_PAGE, self.AD_URL, "aim_sg", "WSSS")
        by_type = {c.type: c for c in charts}
        self.assertEqual(set(by_type), {"ADC", "IAC", "SID", "OTHER"})
        self.assertEqual(
            by_type["IAC"].name, "Instrument Approach Chart - ICAO - RWY 20R - ICH ILS/DME"
        )
        self.assertEqual(
            by_type["IAC"].url,
            "https://aim-sg.caas.gov.sg/aim-content/uploads/aip/15-OCT-2026/AIP/2026-09-03-000000/pdf/SG-AD-2-WSSS-AD-2-WSSS-IAC-5.pdf",
        )
        self.assertEqual(extract_runway(by_type["IAC"].name), "20R")
        self.assertEqual(by_type["SID"].type, "SID")
        self.assertTrue(all(c.source == "aim_sg" for c in charts))
        self.assertEqual(len(charts), 4)  # /old/ link skipped

    DESC_PAGE = """<table>
<tr><td>Aerodrome Chart - ICAO</td><td><a href="../../pdf/SG-AD-2-WSSL-Aerodrome-Chart-ICAO.pdf">P</a></td></tr>
<tr><td>Aerodrome Hotspots</td><td><a href="../../pdf/SG-AD-2-WSSL-Aerodrome-Hotspots.pdf">P</a></td></tr>
<tr><td>Location of Aircraft Stands for Civil Aircraft</td><td><a href="../../pdf/SG-AD-2-WSAP-Location-of-Aircraft-Stands-for-Civil-Aircraft.pdf">P</a></td></tr>
<tr><td>Visual Approach Chart (VAC) - ICAO - RWY 03</td><td><a href="../../pdf/SG-AD-2-WSSL-Visual-Approach-Chart-(VAC)-ICAO-RWY-03.pdf">P</a></td></tr>
<tr><td>Visual Departure Chart - RWY 21</td><td><a href="../../pdf/SG-AD-2-WSSL-Visual-Departure-Chart-RWY-21.pdf">P</a></td></tr>
<tr><td>Instrument Approach Chart - ICAO - RWY 20 - IPS ILS/DME</td><td><a href="../../pdf/SG-AD-2-WSAP-Instrument-Approach-Chart-ICAO-RWY-20-IPS-ILS_DME.pdf">P</a></td></tr>
<tr><td>AD 2.1 Aerodrome location indicator and name</td><td><a href="../../pdf/SG-AD-2-WSSL.pdf">P</a></td></tr>
</table>"""

    def test_parse_descriptive_names(self):
        charts = parse_ad_page(self.DESC_PAGE, self.AD_URL, "aim_sg", "WSSL")
        by_type = {c.type: c for c in charts}
        self.assertEqual(set(by_type), {"ADC", "AGMC", "PDC", "VAC", "OTHER", "IAC"})
        self.assertEqual(by_type["AGMC"].name, "Aerodrome Hotspots")
        self.assertEqual(by_type["PDC"].name, "Location of Aircraft Stands for Civil Aircraft")
        self.assertEqual(extract_runway(by_type["VAC"].name), "03")
        self.assertEqual(extract_runway(by_type["IAC"].name), "20")
        self.assertEqual(len(charts), 6)  # bare data-sheet row skipped

    def test_supports(self):
        provider = AimSgProvider({})
        self.assertTrue(provider.supports("WSSS"))
        self.assertTrue(provider.supports("WSSL"))
        self.assertTrue(provider.supports("WSAP"))
        self.assertTrue(provider.supports("WSAT"))
        self.assertFalse(provider.supports("WIDD"))
        self.assertFalse(provider.supports("SBGR"))

    def test_fetch_discovers_root_and_caches(self):
        calls = {"index": 0, "page": 0}

        class StubResponse:
            def __init__(self, text):
                self.status_code = 200
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if url.rstrip("/").endswith("/aip"):
                    calls["index"] += 1
                    return StubResponse(AimSgTest.INDEX_PAGE)
                calls["page"] += 1
                return StubResponse(AimSgTest.AD_PAGE)

        provider = AimSgProvider({})
        charts = asyncio.run(provider.fetch(StubClient(), "WSSS"))
        self.assertEqual({c.type for c in charts}, {"ADC", "IAC", "SID", "OTHER"})
        self.assertTrue(all(u.startswith("https://aim-sg.caas.gov.sg/") for u in (c.url for c in charts)))
        self.assertEqual(calls["index"], 1)
        self.assertEqual(calls["page"], 1)
        # Second call reuses cached root and page.
        asyncio.run(provider.fetch(StubClient(), "WSSS"))
        self.assertEqual(calls["index"], 1)
        self.assertEqual(calls["page"], 1)
        # Unsupported ICAO short-circuits without any request.
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "SBGR")), [])
        self.assertEqual(calls["index"], 1)


class AimThTest(unittest.TestCase):
    AD_URL = "https://aip.caat.or.th/2026-10-01-AIRAC/html/eAIP/VT-AD-2.VTBS-en-GB.html"
    AD_PAGE = """<table>
<tr><td>Aerodrome Chart - ICAO</td><td><a href="../../graphics/294249.pdf">P</a></td></tr>
<tr><td>Aircraft Parking/Docking Chart - ICAO</td><td><a href="../../graphics/268715.pdf">P</a></td></tr>
<tr><td>Aerodrome Obstacle Chart - ICAO - Type A - RWY 01/19</td><td><a href="../../graphics/284423.pdf">P</a></td></tr>
<tr><td>Precision Approach Terrain Chart - ICAO - RWY 02R/20L</td><td><a href="../../graphics/252520.pdf">P</a></td></tr>
<tr><td>Standard Departure Chart - Instrument (SID) - ICAO - RNAV RWY 19</td><td><a href="../../graphics/310598.pdf">P</a></td></tr>
<tr><td>Instrument Approach Chart - ICAO - RWY 19 - ILS</td><td><a href="../../graphics/400000.pdf">P</a></td></tr>
</table>"""

    def test_parse_graphics_page(self):
        charts = parse_ad_page(self.AD_PAGE, self.AD_URL, "aim_th", "VTBS")
        self.assertEqual(
            {c.type for c in charts}, {"ADC", "PDC", "AOC", "OTHER", "SID", "IAC"}
        )
        adc = [c for c in charts if c.type == "ADC"][0]
        self.assertEqual(
            adc.url,
            "https://aip.caat.or.th/2026-10-01-AIRAC/graphics/294249.pdf",
        )
        self.assertEqual(
            extract_runway([c for c in charts if c.type == "IAC"][0].name), "19"
        )

    def test_supports(self):
        provider = AimThProvider({})
        self.assertTrue(provider.supports("VTBS"))
        self.assertTrue(provider.supports("VTBD"))
        self.assertFalse(provider.supports("WSSS"))
        self.assertFalse(provider.supports("WMKK"))

    def test_effective_package_selection(self):
        provider = AimThProvider({})
        self.assertEqual(provider._effective([]), None)
        self.assertEqual(
            provider._effective(["2020-01-01", "2020-02-01", "2020-01-15"]),
            "2020-02-01",
        )
        self.assertEqual(
            provider._effective(["2099-01-01", "2099-02-01"]), "2099-02-01"
        )


PREFIX = "https://aipchile.dgac.gob.cl/dasa/aip_chile_con_contenido/aipmap/"


class ChileDgacTest(unittest.TestCase):
    PAGE_A = f"""<table>
<tr><td>SANTIAGO / AP Arturo Merino B. <strong>SCEL</strong></td>
 <td>
  <a href="http://aipchile.dgac.gob.cl/dasa/aip_chile_con_contenido/aipmap/SCEL/SCEL%20STAR1.pdf" target="_blank">STAR 1 </a> /
  <a href="http://aipchile.dgac.gob.cl/dasa/aip_chile_con_contenido/aipmap/SCEL/SCEL%20STAR10.pdf" target="_blank">STAR 10</a><br>
  <a href="http://aipchile.dgac.gob.cl/dasa/aip_chile_con_contenido/aipmap/SCEL/SCEL%20IAC10.pdf" target="_blank">IAC 10</a>
  <a href="http://aipchile.dgac.gob.cl/dasa/aip_chile_con_contenido/aipmap/SCEL/SCEL%20ADC.pdf" target="_blank">ADC</a>
  <a href="http://aipchile.dgac.gob.cl/dasa/aip_chile_con_contenido/aipmap/SCEL/LEFT%20BLANK.pdf" target="_blank">#</a>
 </td></tr>
</table>"""
    PAGE_B = f"""<table>
<tr><td>ARICA <strong>SCAR</strong></td>
 <td><a href="http://aipchile.dgac.gob.cl/dasa/aip_chile_con_contenido/aipmap/SCAR/SCAR-STAR%201.pdf">STAR 1</a>
     <a href="http://aipchile.dgac.gob.cl/dasa/aip_chile_con_contenido/aipmap/SCAR/SCAR%20MRVAC.pdf">ATCSMAC</a></td></tr>
<tr><td></td><td><a href="http://aipchile.dgac.gob.cl/dasa/aip_chile_con_contenido/aipmap/VAC%20PDF/SCCL%20VAC.pdf">CALDERA AD CALDERA</a>
     <a href="http://aipchile.dgac.gob.cl/dasa/aip_chile_con_contenido/aipmap/Cartas%20Aeronauticas/SUPERIOR%201.pdf">S-1</a></td></tr>
</table>"""

    def test_parse_index_merges_pages(self):
        index = parse_cl_index([self.PAGE_A, self.PAGE_B])
        self.assertEqual(set(index), {"SCEL", "SCAR", "SCCL"})
        scel = {item["type"]: item for item in index["SCEL"]}
        self.assertEqual({"STAR", "IAC", "ADC"}, set(scel))
        self.assertEqual(scel["ADC"]["name"], "ADC")
        self.assertEqual(scel["ADC"]["url"], PREFIX + "SCEL/SCEL%20ADC.pdf")
        self.assertEqual(scel["IAC"]["name"], "IAC10")
        self.assertTrue(all(i["url"].startswith("https://") for i in index["SCEL"]))
        self.assertEqual(len(index["SCEL"]), 4)  # LEFT BLANK skipped
        # "MRVAC" must not be read as a VAC chart and "Cartas Aeronauticas" is
        # an ENR folder (no ICAO), so it is skipped.
        self.assertEqual([i["type"] for i in index["SCAR"]], ["STAR"])
        self.assertEqual(index["SCCL"][0]["type"], "VAC")

    def test_supports(self):
        provider = ChileDgacProvider({})
        self.assertTrue(provider.supports("SCEL"))
        self.assertTrue(provider.supports("SCTE"))
        self.assertTrue(provider.supports("SHCD"))
        self.assertFalse(provider.supports("SAEZ"))
        self.assertFalse(provider.supports("SKBO"))

    def test_does_not_derive_runway_from_numbers(self):
        self.assertFalse(ChileDgacProvider.derive_runway)

    def test_fetch_uses_stub_client_and_caches(self):
        calls = {"n": 0}

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                calls["n"] += 1
                return StubResponse(ChileDgacTest.PAGE_A + ChileDgacTest.PAGE_B)

        provider = ChileDgacProvider({})
        charts = asyncio.run(provider.fetch(StubClient(), "SCEL"))
        self.assertEqual({c.type for c in charts}, {"STAR", "IAC", "ADC"})
        self.assertTrue(all(c.source == "chile_dgac" for c in charts))
        first = calls["n"]
        self.assertEqual(first, len(provider.index_pages))
        # Second call reuses the cached index (no new requests).
        asyncio.run(provider.fetch(StubClient(), "SCEL"))
        self.assertEqual(calls["n"], first)
        # Unsupported ICAO short-circuits without any request.
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "SBGR")), [])
        self.assertEqual(calls["n"], first)


class FaCaaTest(unittest.TestCase):
    AIP = """<table>
<tr><td>AIP Charts/Attachments to S041-25/</td>
 <td>FALE ILS Y RWY 06 v2.1</td>
 <td><a href="https://caasanwebsitestorage.blob.core.windows.net/aip-charts/FALE ILS Y RWY 06 v2.1.pdf">Download</a></td></tr>
<tr><td>AIP Charts/Attachments to S110-25/</td>
 <td>S110-25 FAKM RNP-01 RWY 02 v3.2</td>
 <td><a href="https://caasanwebsitestorage.blob.core.windows.net/aip-charts/S110-25 FAKM RNP-01 RWY 02_v3.2.pdf">Download</a></td></tr>
<tr><td>AIP Charts/Attachments to S090-26/</td>
 <td>S090-26 Charts FAOR EXOBI 1D DEP-25 RWY 21R v6.0</td>
 <td><a href="https://caasanwebsitestorage.blob.core.windows.net/aip-charts/S090-26 Charts FAOR EXOBI 1D DEP-25 RWY 21R_v6.0.pdf">Download</a></td></tr>
<tr><td>AIP Charts/Attachments to S070-26/</td>
 <td>FAPE RAD-01 ATC Surveillance Minimum Altitude v4.0</td>
 <td><a href="https://caasanwebsitestorage.blob.core.windows.net/aip-charts/FAPE RAD-01 ATC Surveillance Minimum Altitude v4.0.pdf">Download</a></td></tr>
<tr><td>FAGG ILS-01</td><td></td><td>5. AIP Charts</td>
 <td><a href="https://caasanwebsitestorage.blob.core.windows.net/aip-ammendments/FAGG ILS-01.pdf">Download</a></td></tr>
</table>"""
    AMENDMENTS = """<table>
<tr><td>FA_AD_2_FACT_EN</td><td></td><td>4. AD</td>
 <td><a href="https://caasanwebsitestorage.blob.core.windows.net/aip-ammendments/FA_AD_2_FACT_EN.pdf">Download</a></td></tr>
<tr><td>Control sheet</td><td></td><td>1. GEN</td>
 <td><a href="https://caasanwebsitestorage.blob.core.windows.net/aip-ammendments/Control sheet.pdf">Download</a></td></tr>
<tr><td>FA_ENR_3_2_EN</td><td></td><td>3. ENR</td>
 <td><a href="https://caasanwebsitestorage.blob.core.windows.net/aip-ammendments/FA_ENR_3_2_EN.pdf">Download</a></td></tr>
<tr><td>Terms</td><td></td><td></td>
 <td><a href="https://caasanwebsitestorage.blob.core.windows.net/shared-documents/SACAA%20Terms%20of%20Use.pdf">Download</a></td></tr>
</table>"""

    def test_classify_description(self):
        self.assertEqual(classify_fa("FALE ILS Y RWY 06"), "IAC")
        self.assertEqual(classify_fa("FAKM RNP-01 RWY 02"), "IAC")
        self.assertEqual(classify_fa("FAOR EXOBI 1D DEP-25 RWY 21R"), "SID")
        self.assertEqual(classify_fa("FAOR ARR-08"), "STAR")
        self.assertEqual(classify_fa("FAPE RAD-01 ATC Surveillance Minimum Altitude"), "MIN")
        self.assertEqual(classify_fa("Aerodrome Chart"), "ADC")
        self.assertEqual(classify_fa("something unknown"), "OTHER")

    def test_pretty_name_strips_prefix_and_amendment(self):
        self.assertEqual(fa_pretty_name("FAKM", "S110-25 FAKM RNP-01 RWY 02 v3.2"), "RNP-01 RWY 02 v3.2")
        self.assertEqual(
            fa_pretty_name("FAOR", "S090-26 Charts FAOR EXOBI 1D DEP-25 RWY 21R_v6.0"),
            "EXOBI 1D DEP-25 RWY 21R v6.0",
        )

    def test_runway_of_requires_rwy_token(self):
        self.assertEqual(fa_runway_of("ILS Y RWY 06 v2.1"), "06")
        self.assertEqual(fa_runway_of("EXOBI 1D DEP-25 RWY 21R v6.0"), "21R")
        # A bare sequence number is not a runway.
        self.assertEqual(fa_runway_of("FAGG ILS-01"), "")
        self.assertEqual(fa_runway_of("nothing here"), "")

    def test_parse_page(self):
        index = parse_fa_page(self.AIP)
        self.assertEqual(set(index), {"FALE", "FAKM", "FAOR", "FAPE", "FAGG"})
        fale = index["FALE"][0]
        self.assertEqual(fale["type"], "IAC")
        self.assertEqual(fale["runway"], "06")
        self.assertEqual(fale["name"], "ILS Y RWY 06 v2.1")
        self.assertTrue(fale["url"].startswith("https://caasanwebsitestorage"))
        self.assertEqual(index["FAOR"][0]["type"], "SID")
        self.assertEqual(index["FAPE"][0]["type"], "MIN")
        self.assertEqual(index["FAGG"][0]["runway"], "")

    def test_parse_page_amendment_sections(self):
        index = parse_fa_page(self.AMENDMENTS)
        self.assertEqual(set(index), {"FACT"})
        self.assertEqual(index["FACT"][0]["type"], "OTHER")
        self.assertEqual(index["FACT"][0]["name"], "AIP AD 2 FACT (section)")

    def test_supports(self):
        provider = FaCaaProvider({})
        self.assertTrue(provider.supports("FAOR"))
        self.assertTrue(provider.supports("FACT"))
        self.assertFalse(provider.supports("SBGR"))
        self.assertFalse(provider.supports("EGLL"))

    def test_does_not_derive_runway_from_numbers(self):
        self.assertFalse(FaCaaProvider.derive_runway)

    def test_fetch_uses_stub_client_and_caches(self):
        calls = {"n": 0}

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                calls["n"] += 1
                text = FaCaaTest.AIP if url.endswith("/aip/") else FaCaaTest.AMENDMENTS
                return StubResponse(text)

        provider = FaCaaProvider({})
        charts = asyncio.run(provider.fetch(StubClient(), "FAOR"))
        self.assertEqual({c.type for c in charts}, {"SID"})
        self.assertTrue(all(c.source == "fa_caa" for c in charts))
        self.assertEqual(charts[0].runway, "21R")
        first = calls["n"]
        self.assertEqual(first, len(provider.pages))
        asyncio.run(provider.fetch(StubClient(), "FACT"))
        self.assertEqual(calls["n"], first)  # cached index
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "SBGR")), [])
        self.assertEqual(calls["n"], first)


class LpNavTest(unittest.TestCase):
    AD = """<table>
<tr class="Table-row-type-1"><td>Aerodrome Chart – ICAO</td><td/></tr>
<tr><td/><td><div class="graphic-box"><a href="../../graphics/eAIP/LP_AD_2_LPPT_01-1_en.pdf">x</a></div></td></tr>
<tr><td>Instrument Approach Chart – ICAO (ILS RWY 02 CAT II &amp; III)</td><td/></tr>
<tr><td/><td><div class="graphic-box"><a href="../../graphics/eAIP/LP_AD_2_LPPT_12-1_en.pdf">x</a></div></td></tr>
<tr><td>ATC Surveillance Minimum Altitude Chart – ICAO</td><td/></tr>
<tr><td/><td><div class="graphic-box"><a href="../../graphics/eAIP/LP_AD_2_LPPT_11-1_en.pdf">x</a></div></td></tr>
<tr><td>Standard Departure Chart – Instrument (SID) – ICAO (RNAV RWY 02)</td><td/></tr>
<tr><td/><td><div class="graphic-box"><a href="../../graphics/eAIP/LP_AD_2_LPPT_08-5_en.pdf">x</a></div></td></tr>
<tr><td/><td><div class="graphic-box"><a href="../../graphics/eAIP/LP_AD_2_LPPT_08-5_en.pdf">x</a></div></td></tr>
</table>"""

    def test_classify_lp(self):
        self.assertEqual(classify_lp("Aerodrome Chart – ICAO", "f.pdf"), "ADC")
        self.assertEqual(classify_lp("Aircraft Parking/Docking Chart – ICAO", "f.pdf"), "PDC")
        self.assertEqual(
            classify_lp("ATC Surveillance Minimum Altitude Chart – ICAO", "f.pdf"), "MIN"
        )
        self.assertEqual(
            classify_lp("Instrument Approach Chart – ICAO (ILS RWY 02)", "f.pdf"), "IAC"
        )
        self.assertEqual(
            classify_lp("Standard Departure Chart – Instrument (SID) – ICAO", "f.pdf"), "SID"
        )
        self.assertEqual(
            classify_lp("Standard Arrival Chart – Instrument (STAR) – ICAO", "f.pdf"), "STAR"
        )
        self.assertEqual(classify_lp("Visual Approach Chart – ICAO", "f.pdf"), "VAC")
        self.assertEqual(classify_lp("something odd", "f.pdf"), "OTHER")

    def test_parse_ad_page_pairs_rows(self):
        url = "https://ais.nav.pt/x/html/eAIP/LP-AD-2.LPPT-en-PT.html"
        charts = parse_lp_ad_page(self.AD, url, "lp_nav", "LPPT")
        types = {c.type for c in charts}
        self.assertEqual(types, {"ADC", "IAC", "MIN", "SID"})
        by_type = {c.type: c for c in charts}
        self.assertEqual(by_type["ADC"].name, "Aerodrome Chart – ICAO")
        self.assertEqual(by_type["IAC"].name, "Instrument Approach Chart – ICAO (ILS RWY 02 CAT II & III)")
        # The runway is derived by the service from the title (derive_runway).
        self.assertEqual(extract_runway(by_type["IAC"].name), "02")
        self.assertEqual(
            by_type["SID"].url,
            "https://ais.nav.pt/x/graphics/eAIP/LP_AD_2_LPPT_08-5_en.pdf",
        )
        self.assertEqual(len(charts), 4)  # duplicate link row collapsed

    def test_supports(self):
        provider = LpNavProvider({})
        self.assertTrue(provider.supports("LPPT"))
        self.assertTrue(provider.supports("LPMA"))
        self.assertTrue(provider.supports("LPLA"))
        self.assertFalse(provider.supports("LIRF"))
        self.assertFalse(provider.supports("LEMD"))

    def test_ad_page_url(self):
        provider = LpNavProvider({})
        root = "https://ais.nav.pt/x/eAIP_Online/eAIP/html/"
        self.assertEqual(
            provider.ad_page_url(root, "LPPT"),
            "https://ais.nav.pt/x/eAIP_Online/eAIP/html/eAIP/LP-AD-2.LPPT-en-PT.html",
        )

    def test_fetch_uses_stub_client_and_caches(self):
        calls = {"n": 0}

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                calls["n"] += 1
                if "index.html" in url:
                    return StubResponse("<frameset/>")
                return StubResponse(LpNavTest.AD)

        provider = LpNavProvider({})
        charts = asyncio.run(provider.fetch(StubClient(), "LPPT"))
        self.assertEqual({c.source for c in charts}, {"lp_nav"})
        first = calls["n"]
        asyncio.run(provider.fetch(StubClient(), "LPPT"))
        self.assertEqual(calls["n"], first)  # cached page
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "LIRF")), [])
        self.assertEqual(calls["n"], first)


class EbSkeyesTest(unittest.TestCase):
    AD = """<table>
<tr><td>AD 2.EBBR-ADC.01</td><td>Aerodrome Chart - ICAO</td></tr>
<tr><td><div class="graphic-box"><img src="../images/application_pdf.png"/><a href="../../graphics/eAIP/EBBR_ADC01_v66.pdf">x</a></div></td></tr>
<tr><td>AD 2.EBBR-APDC.01</td><td>Aircraft Parking/Docking Chart - ICAO</td></tr>
<tr><td><a href="../../graphics/eAIP/EBBR_APDC01_v93.pdf">x</a></td></tr>
<tr><td>AD 2.EBBR-ATCSMAC.01</td><td>ATC Surveillance Minimum Altitude Chart - ICAO</td></tr>
<tr><td><a href="../../graphics/eAIP/EBBR_ATCSMAC01_v13.pdf">x</a></td></tr>
<tr><td>AD 2.EBBR-SID.01</td><td>Standard Departure Chart - Instrument (SID) - ICAO: RWY 01</td></tr>
<tr><td><a href="../../graphics/eAIP/EBBR_SID01_v37.pdf">x</a></td></tr>
<tr><td>AD 2.EBBR-IAC.07</td><td>Instrument Approach Chart - ICAO: RWY 07L</td></tr>
<tr><td><a href="../../graphics/eAIP/EBBR_IAC07a_v20.pdf">x</a></td></tr>
</table>"""

    def test_classify_eb(self):
        self.assertEqual(classify_eb("ADC"), "ADC")
        self.assertEqual(classify_eb("GMC"), "AGMC")
        self.assertEqual(classify_eb("APDC"), "APDC")
        self.assertEqual(classify_eb("AOC"), "AOC")
        self.assertEqual(classify_eb("ATCSMAC"), "MIN")
        self.assertEqual(classify_eb("SID"), "SID")
        self.assertEqual(classify_eb("STAR"), "STAR")
        self.assertEqual(classify_eb("IAC"), "IAC")
        self.assertEqual(classify_eb("VAC"), "VAC")
        self.assertEqual(classify_eb("ZZZ"), "OTHER")

    def test_parse_ad_page(self):
        url = "https://ops.skeyes.be/x/eAIP_Main/html/eAIP/EB-AD-2.EBBR-en-GB.html"
        charts = parse_eb_ad_page(self.AD, url, "eb_skeyes", "EBBR")
        self.assertEqual({c.type for c in charts}, {"ADC", "APDC", "MIN", "SID", "IAC"})
        by_type = {c.type: c for c in charts}
        self.assertEqual(by_type["ADC"].name, "Aerodrome Chart - ICAO")
        self.assertEqual(by_type["MIN"].name, "ATC Surveillance Minimum Altitude Chart - ICAO")
        self.assertEqual(
            by_type["SID"].url,
            "https://ops.skeyes.be/x/eAIP_Main/graphics/eAIP/EBBR_SID01_v37.pdf",
        )
        self.assertEqual(extract_runway(by_type["IAC"].name), "07L")
        self.assertEqual(len(charts), 5)

    def test_supports(self):
        provider = EbSkeyesProvider({})
        self.assertTrue(provider.supports("EBBR"))
        self.assertTrue(provider.supports("ELLX"))
        self.assertTrue(provider.supports("EBAW"))
        self.assertFalse(provider.supports("LPPT"))
        restrictive = EbSkeyesProvider({"restrict_to": ["EB"]})
        self.assertTrue(restrictive.supports("EBBR"))
        self.assertFalse(restrictive.supports("ELLX"))

    def test_ad_page_url(self):
        provider = EbSkeyesProvider(
            {"html_root": "https://ops.skeyes.be/x/eAIP_Main/html/"}
        )
        self.assertEqual(
            provider.ad_page_url("EBBR"),
            "https://ops.skeyes.be/x/eAIP_Main/html/eAIP/EB-AD-2.EBBR-en-GB.html",
        )

    def test_fetch_uses_stub_client_and_caches(self):
        calls = {"n": 0}

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                calls["n"] += 1
                return StubResponse(EbSkeyesTest.AD)

        provider = EbSkeyesProvider({})
        charts = asyncio.run(provider.fetch(StubClient(), "EBBR"))
        self.assertEqual({c.source for c in charts}, {"eb_skeyes"})
        first = calls["n"]
        asyncio.run(provider.fetch(StubClient(), "EBBR"))
        self.assertEqual(calls["n"], first)  # cached page
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "LPPT")), [])
        self.assertEqual(calls["n"], first)


class EnAvinorTest(unittest.TestCase):
    AD = """<table>
<tr><td><p>Aerodrome Chart</p></td><td><a href="../../graphics/644092.pdf">AD 2 ENGM 2 - 1</a></td></tr>
<tr><td><p>Aerodrome Ground Movement Chart</p></td><td><a href="../../graphics/638576.pdf">AD 2 ENGM 2 - 2</a></td></tr>
<tr><td><p>Aircraft Parking/Docking Chart</p></td><td><a href="../../graphics/640884.pdf">AD 2 ENGM 2 - 4</a></td></tr>
<tr><td><p>Precision Approach Terrain Chart (PATC) RWY 01R</p></td><td><a href="../../graphics/372141.pdf">AD 2 ENGM 3 - 1</a></td></tr>
<tr><td><p>Standard Departure Chart Instrument (RNAV) - RWY 01R</p></td><td><a href="../../graphics/534574.pdf">AD 2 ENGM 4 - 5</a></td></tr>
<tr><td><p>Standard Arrival Chart Instrument - RWY 19L</p></td><td><a href="../../graphics/534811.pdf">AD 2 ENGM 4 - 28</a></td></tr>
<tr><td><p>ILS Y or LOC Y RWY 01R CAT II &amp; III</p></td><td><a href="../../graphics/623556.pdf">AD 2 ENGM 5 - 1</a></td></tr>
<tr><td><p>Omni-directional Departure - RWY 01L</p></td><td><a href="../../graphics/202730.pdf">AD 2 ENGM 4 - 4</a></td></tr>
</table>"""

    def test_classify_en(self):
        self.assertEqual(classify_en("Aerodrome Chart"), "ADC")
        self.assertEqual(classify_en("Aerodrome Ground Movement Chart"), "AGMC")
        self.assertEqual(classify_en("Aircraft Parking/Docking Chart"), "PDC")
        self.assertEqual(classify_en("Precision Approach Terrain Chart (PATC) RWY 01R"), "OTHER")
        self.assertEqual(classify_en("Standard Departure Chart Instrument - RWY 01R"), "SID")
        self.assertEqual(classify_en("Standard Arrival Chart Instrument - RWY 19L"), "STAR")
        self.assertEqual(classify_en("ILS Y or LOC Y RWY 01R CAT II & III"), "IAC")
        self.assertEqual(classify_en("Omni-directional Departure - RWY 01L"), "SID")
        self.assertEqual(classify_en("De-ice Areas Chart"), "OTHER")
        self.assertEqual(classify_en("something odd"), "")

    def test_runway_of(self):
        self.assertEqual(en_runway_of("ILS Y or LOC Y RWY 01R CAT II & III"), "01R")
        self.assertEqual(en_runway_of("Standard Departure Chart Instrument - RWY 01L"), "01L")
        self.assertEqual(en_runway_of("Aerodrome Chart"), "")

    def test_parse_ad_page(self):
        url = "https://aim-prod.avinor.no/x/html/eAIP/EN-AD-2.ENGM-en-GB.html"
        charts = parse_en_ad_page(self.AD, url, "en_avinor")
        self.assertEqual(
            {c.type for c in charts}, {"ADC", "AGMC", "PDC", "OTHER", "SID", "STAR", "IAC"}
        )
        by_type = {c.type: c for c in charts}
        self.assertEqual(by_type["ADC"].name, "Aerodrome Chart")
        self.assertEqual(by_type["IAC"].runway, "01R")
        self.assertEqual(
            by_type["IAC"].url,
            "https://aim-prod.avinor.no/x/graphics/623556.pdf",
        )
        self.assertEqual(len(charts), 8)

    def test_supports_and_root(self):
        provider = EnAvinorProvider({})
        self.assertTrue(provider.supports("ENGM"))
        self.assertFalse(provider.supports("EKCH"))

        calls = {"n": 0}

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                calls["n"] += 1
                if "history" in url:
                    return StubResponse(
                        '<a href="2026-09-03-AIRAC/html/index-no-NO.html">x</a>'
                    )
                return StubResponse(EnAvinorTest.AD)

        charts = asyncio.run(provider.fetch(StubClient(), "ENGM"))
        self.assertEqual({c.source for c in charts}, {"en_avinor"})
        first = calls["n"]
        asyncio.run(provider.fetch(StubClient(), "ENGM"))
        self.assertEqual(calls["n"], first)  # cached root + page
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "EKCH")), [])
        self.assertEqual(calls["n"], first)


class EfAisTest(unittest.TestCase):
    AD = """<table>
<tr><td>ADC</td><td><a href="../documents/Root_WePub/ANSFI/Charts/AD/EFHK/EF_AD_2_EFHK_ADC.pdf">x</a></td></tr>
<tr><td>ATCSMAC</td><td><a href="../documents/Root_WePub/ANSFI/Charts/AD/EFHK/EF_AD_2_EFHK_ATCSMAC.pdf">x</a></td></tr>
<tr><td>ILS CAT II &amp; III or LOC RWY 04L</td><td><a href="../documents/Root_WePub/ANSFI/Charts/AD/EFHK/EF_AD_2_EFHK_04L_ILS.pdf">x</a></td></tr>
<tr><td>RNAV SID RWY 04R</td><td><a href="../documents/Root_WePub/ANSFI/Charts/AD/EFHK/EF_AD_2_EFHK_04R_SIDR.pdf">x</a></td></tr>
<tr><td>RNAV STAR RWY 33</td><td><a href="../documents/Root_WePub/ANSFI/Charts/AD/EFHK/EF_AD_2_EFHK_33_STAR.pdf">x</a></td></tr>
<tr><td>AOC RWY 04L/22R</td><td><a href="../documents/Root_WePub/ANSFI/Charts/AD/EFHK/EF_AD_2_EFHK_04L22R_AOC.pdf">x</a></td></tr>
</table>"""
    MENU = (
        "<a href='EF-AD 2 EFHK - HELSINKI-VANTAA 1-fi-FI.html#x'>x</a>"
        "<a href='EF-AD 2 EFVA - VAASA 1-fi-FI.html#x'>x</a>"
    )

    def test_classify_and_runway(self):
        self.assertEqual(classify_ef("EF_AD_2_EFHK_04L_ILS.pdf"), "IAC")
        self.assertEqual(classify_ef("EF_AD_2_EFHK_04R_SIDR.pdf"), "SID")
        self.assertEqual(classify_ef("EF_AD_2_EFHK_33_STAR.pdf"), "STAR")
        self.assertEqual(classify_ef("EF_AD_2_EFHK_ADC.pdf"), "ADC")
        self.assertEqual(classify_ef("EF_AD_2_EFHK_ATCSMAC.pdf"), "MIN")
        self.assertEqual(classify_ef("EF_AD_2_EFHK_04L22R_AOC.pdf"), "AOC")
        self.assertEqual(classify_ef("EF_AD_2_EFHK_AGMC_A388.pdf"), "AGMC")
        self.assertEqual(ef_runway("EF_AD_2_EFHK_04L_ILS.pdf"), "04L")
        self.assertEqual(ef_runway("EF_AD_2_EFHK_33_STAR.pdf"), "33")
        self.assertEqual(ef_runway("EF_AD_2_EFHK_04L22R_AOC.pdf"), "")  # two ends

    def test_parse_ad_page(self):
        url = "https://www.ais.fi/eaip/ed/eAIP/EF-AD%202%20EFHK%20-%20X%201-fi-FI.html"
        charts = parse_ef_ad_page(self.AD, url, "ef_ais")
        self.assertEqual({c.type for c in charts}, {"ADC", "MIN", "IAC", "SID", "STAR", "AOC"})
        by_name = {c.name: c for c in charts}
        self.assertEqual(by_name["ILS CAT II & III or LOC RWY 04L"].runway, "04L")
        self.assertEqual(by_name["ADC"].type, "ADC")
        self.assertTrue(by_name["ILS CAT II & III or LOC RWY 04L"].url.endswith("EF_AD_2_EFHK_04L_ILS.pdf"))

    def test_supports_and_fetch(self):
        provider = EfAisProvider({})
        self.assertTrue(provider.supports("EFHK"))
        self.assertFalse(provider.supports("ENGM"))

        calls = {"n": 0}

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                calls["n"] += 1
                if "/eaip/" in url and "menu" not in url and "AD" not in url:
                    return StubResponse('<a href="01 OCT 2026_2026_10_01\\index.html">x</a>')
                if "menu" in url:
                    return StubResponse(EfAisTest.MENU)
                return StubResponse(EfAisTest.AD)

        charts = asyncio.run(provider.fetch(StubClient(), "EFHK"))
        self.assertEqual({c.source for c in charts}, {"ef_ais"})
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "ENGM")), [])


class EsLfvTest(unittest.TestCase):
    AD = """<table>
<tr><td><span>Aerodrome Chart - ICAO</span></td><td><a href="../documents/Root/SWEDEN/Charts/AD/ESSA/2. AD Chart/ESSA AD Chart.pdf">x</a></td></tr>
<tr><td><span>Aerodrome Ground Movement Chart - Arrival</span></td><td><a href="../documents/Root/SWEDEN/Charts/AD/ESSA/2. AD Chart/ESSA AD Ground Movement Chart Arrival.pdf">x</a></td></tr>
<tr><td><span>PD Chart</span></td><td><a href="../documents/Root/SWEDEN/Charts/AD/ESSA/2. AD Chart/ESSA PD Chart.pdf">x</a></td></tr>
<tr><td><span>RNAV SID RWY 01L</span></td><td><a href="../documents/Root/SWEDEN/Charts/AD/ESSA/6. SID and STAR/ESSA RNAV SID RWY 01L.pdf">x</a></td></tr>
<tr><td><span>RNAV STAR RWY 26</span></td><td><a href="../documents/Root/SWEDEN/Charts/AD/ESSA/6. SID and STAR/ESSA RNAV STAR RWY 26.pdf">x</a></td></tr>
<tr><td><span>ILS or LOC RWY 01R</span></td><td><a href="../documents/Root/SWEDEN/Charts/AD/ESSA/8. IAC/ESSA ILS or LOC RWY 01R.pdf">x</a></td></tr>
<tr><td><span>AOC RWY 01L/19R</span></td><td><a href="../documents/Root/SWEDEN/Charts/AD/ESSA/3. AOC/ESSA AOC RWY 01L_19R.pdf">x</a></td></tr>
<tr><td><span>SMAC</span></td><td><a href="../documents/Root/SWEDEN/Charts/AD/ESSA/7. Surveillance Minimum Altitude Chart/ESSA SMAC.pdf">x</a></td></tr>
</table>"""
    OFFLINE = (
        "<h2>Currently Effective Issue</h2>"
        '<a href="AIP AMDT 1-2026_2026_08_07\\index-v2.html">07 Aug 2026</a>'
        "<h2>Next Issues</h2>"
        '<a href="AIRAC AIP AMDT 6-2026_2026_10_29\\index-v2.html">29 Oct 2026</a>'
        "<h2>Expired Issues (Archives)</h2>"
        '<a href="AIRAC AIP AMDT 5-2026_2026_08_06\\index-v2.html">06 Aug 2026</a>'
    )
    MENU = (
        'const DATASOURCE = {"tabs":[{"contents":{"en-GB":{"menu":[{"title":'
        '"AD 2 ESSA STOCKHOLM-ARLANDA ","href":"ES-AD 2 ESSA STOCKHOLM-ARLANDA 1-en-GB.html#x",'
        '"children":[]}]}}}]};'
    )

    def test_classify(self):
        self.assertEqual(classify_se(".../2. AD Chart/ESSA AD Chart.pdf", "Aerodrome Chart - ICAO"), "ADC")
        self.assertEqual(classify_se(".../2. AD Chart/ESSA PD Chart.pdf", "PD Chart"), "PDC")
        self.assertEqual(classify_se(".../6. SID and STAR/ESSA RNAV SID RWY 01L.pdf", "RNAV SID RWY 01L"), "SID")
        self.assertEqual(classify_se(".../6. SID and STAR/ESSA RNAV STAR RWY 26.pdf", "RNAV STAR RWY 26"), "STAR")
        self.assertEqual(classify_se(".../8. IAC/ESSA ILS or LOC RWY 01R.pdf", "ILS or LOC RWY 01R"), "IAC")
        self.assertEqual(classify_se(".../3. AOC/ESSA AOC RWY 01L_19R.pdf", "AOC RWY 01L/19R"), "AOC")
        self.assertEqual(classify_se(".../7. Surveillance Minimum Altitude Chart/ESSA SMAC.pdf", "SMAC"), "MIN")

    def test_runway(self):
        self.assertEqual(se_runway("ILS or LOC RWY 01R", "ESSA ILS or LOC RWY 01R.pdf"), "01R")
        self.assertEqual(se_runway("AOC RWY 01L/19R", "ESSA AOC RWY 01L_19R.pdf"), "")
        self.assertEqual(se_runway("Aerodrome Chart - ICAO", "ESSA AD Chart.pdf"), "")

    def test_parse_ad_page(self):
        url = "https://aro.lfv.se/content/eaip/AIP AMDT 1-2026_2026_08_07/eAIP/ES-AD 2 ESSA X 1-en-GB.html"
        charts = parse_se_ad_page(self.AD, url, "es_lfv")
        self.assertEqual(
            {c.type for c in charts}, {"ADC", "AGMC", "PDC", "SID", "STAR", "IAC", "AOC", "MIN"}
        )
        by_type = {c.type: c for c in charts}
        self.assertEqual(by_type["IAC"].runway, "01R")
        self.assertTrue(by_type["ADC"].url.endswith("ESSA AD Chart.pdf"))
        self.assertEqual(len(charts), 8)

    def test_parse_menu(self):
        menu = parse_se_menu(self.MENU)
        self.assertEqual(
            menu.get("ESSA"), "ES-AD 2 ESSA STOCKHOLM-ARLANDA 1-en-GB.html"
        )

    def test_fetch_effective_issue(self):
        provider = EsLfvProvider({})
        self.assertTrue(provider.supports("ESSA"))
        self.assertFalse(provider.supports("EKCH"))

        calls = {"root": 0}

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if "default_offline" in url:
                    calls["root"] += 1
                    return StubResponse(EsLfvTest.OFFLINE)
                if url.endswith("datasource.js"):
                    return StubResponse(EsLfvTest.MENU)
                return StubResponse(EsLfvTest.AD)

        charts = asyncio.run(provider.fetch(StubClient(), "ESSA"))
        self.assertEqual({c.source for c in charts}, {"es_lfv"})
        self.assertIn("AIP AMDT 1-2026_2026_08_07", charts[0].url)
        self.assertNotIn("2026_10_29", charts[0].url)
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "EKCH")), [])


class EeEansTest(unittest.TestCase):
    AD = """<table>
<tr><td><p>Aerodrome Chart - ICAO</p></td><td><a href="../../graphics/eAIP/AIRAC-AMDT-03-2026/AD_2_EETN_ADC_en.pdf">x</a></td></tr>
<tr><td><p>Standard Departure Chart - Instrument - ICAO - EETN RNAV SID</p></td><td><a href="../../graphics/eAIP/AIRAC-AMDT-06-2026/AD_2_EETN_RNAV_SID_08_en.pdf">x</a></td></tr>
<tr><td><p>Standard Arrival Chart - Instrument - ICAO</p></td><td><a href="../../graphics/eAIP/AIRAC-AMDT-03-2026/AD_2_EETN_STAR_08_en.pdf">x</a></td></tr>
<tr><td><p>Instrument Approach Chart - ICAO - RWY 08 - ILS</p></td><td><a href="../../graphics/eAIP/AIRAC-AMDT-03-2026/AD_2_EETN_IAC_08_1_en.pdf">x</a></td></tr>
</table>"""
    INDEX = (
        '<a href="https://eaip.eans.ee/2026-10-01/html/index-en-GB.html">01 OCT 2026</a>'
        '<a href="https://eaip.eans.ee/2026-11-26/html/index-en-GB.html">26 NOV 2026</a>'
    )

    def test_supports(self):
        provider = EeEansProvider({})
        self.assertTrue(provider.supports("EETN"))
        self.assertFalse(provider.supports("LKPR"))

    def test_edition_regex(self):
        found = EE_EDITION_RE.findall(self.INDEX)
        self.assertEqual(len(found), 2)
        self.assertEqual(found[0][0], "https://eaip.eans.ee/2026-10-01/html/index-en-GB.html")

    def test_ad_page_url(self):
        provider = EeEansProvider({})
        url = provider.ad_page_url("https://eaip.eans.ee/2026-10-01/html/", "EETN")
        self.assertEqual(
            url, "https://eaip.eans.ee/2026-10-01/html/eAIP/EE-AD-2.EETN-en-GB.html"
        )

    def test_fetch(self):
        provider = EeEansProvider({})

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if "aim.eans.ee" in url:
                    return StubResponse(EeEansTest.INDEX)
                return StubResponse(EeEansTest.AD)

        charts = asyncio.run(provider.fetch(StubClient(), "EETN"))
        self.assertEqual({c.source for c in charts}, {"ee_eans"})
        self.assertEqual({c.type for c in charts}, {"ADC", "SID", "STAR", "IAC"})
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "LKPR")), [])


class CzRlpTest(unittest.TestCase):
    AD = """<table>
<tr><td><p>Aerodrome chart - ICAO</p></td><td><a href="../../graphics/a2-pr-adc.pdf">x</a></td></tr>
<tr><td><p>Aircraft Parking / Docking Chart - ICAO</p></td><td><a href="../../graphics/a2-pr-pdc1.pdf">x</a></td></tr>
<tr><td><p>Standard Departure Chart - Instrument - ICAO RWY 24</p></td><td><a href="../../graphics/a2-pr-sid24.pdf">x</a></td></tr>
<tr><td><p>Instrument Approach Chart - ICAO RWY 24</p></td><td><a href="../../graphics/a2-pr-iac24.pdf">x</a></td></tr>
</table>"""

    def test_supports(self):
        provider = CzRlpProvider({})
        self.assertTrue(provider.supports("LKPR"))
        self.assertFalse(provider.supports("EETN"))

    def test_root_and_fetch(self):
        provider = CzRlpProvider({})

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                return StubResponse(CzRlpTest.AD)

        root = asyncio.run(provider._root_cached(StubClient()))
        self.assertEqual(root, "https://aim.rlp.cz/eaip/html/")
        charts = asyncio.run(provider.fetch(StubClient(), "LKPR"))
        self.assertEqual({c.source for c in charts}, {"cz_rlp"})
        self.assertEqual({c.type for c in charts}, {"ADC", "PDC", "SID", "IAC"})
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "EETN")), [])


class SkLpsTest(unittest.TestCase):
    AD = """<table>
<tr><td><p>Aerodrome Chart - ICAO</p></td><td><a href="../../pdf/aip/LZ_AD_2_LZIB_2-1_en.pdf">x</a></td></tr>
<tr><td><p>Standard Departure Chart - Instrument (SID) - ICAO RWY 22</p></td><td><a href="../../pdf/aip/LZ_AD_2_LZIB_5-1_en.pdf">x</a></td></tr>
<tr><td><p>Instrument Approach Chart - ICAO ILS RWY 22</p></td><td><a href="../../pdf/aip/LZ_AD_2_LZIB_7-1_en.pdf">x</a></td></tr>
</table>"""
    INDEX = (
        '<a href="https://aim.lps.sk/web/eAIP_SR/AIP_SR_EFF_01OCT2026_amdt/html/LZ-frameset-en-SK.html">x</a>'
        '<a href="https://aim.lps.sk/web/eAIP_SR/AIP_SR_EFF_29OCT2026_amdt/html/LZ-frameset-en-SK.html">x</a>'
    )

    def test_supports(self):
        provider = SkLpsProvider({})
        self.assertTrue(provider.supports("LZIB"))
        self.assertFalse(provider.supports("LKPR"))

    def test_ad_page_url(self):
        provider = SkLpsProvider({})
        url = provider.ad_page_url(
            "https://aim.lps.sk/web/eAIP_SR/AIP_SR_EFF_01OCT2026_amdt/html/", "LZIB"
        )
        self.assertEqual(
            url,
            "https://aim.lps.sk/web/eAIP_SR/AIP_SR_EFF_01OCT2026_amdt/html/"
            "LZ-AD-2.LZIB-en-SK.html",
        )

    def test_edition_regex(self):
        found = SK_EDITION_RE.findall(self.INDEX)
        self.assertEqual(len(found), 2)

    def test_fetch(self):
        provider = SkLpsProvider({})

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if "fn=200" in url:
                    return StubResponse(SkLpsTest.INDEX)
                return StubResponse(SkLpsTest.AD)

        charts = asyncio.run(provider.fetch(StubClient(), "LZIB"))
        self.assertEqual({c.source for c in charts}, {"sk_lps"})
        self.assertEqual({c.type for c in charts}, {"ADC", "SID", "IAC"})
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "LKPR")), [])


class LvLgsTest(unittest.TestCase):
    AD = """<table>
<tr><td><p>Aerodrome Chart - ICAO</p></td><td><a href="../../pdf/aip/1598_EVRA_2_24_1.pdf">x</a></td></tr>
<tr><td><p>Instrument Approach Chart - ICAO ILS RWY 18</p></td><td><a href="../../pdf/aip/EV-AD-2-EVRA-IAC-1.pdf">x</a></td></tr>
</table>"""
    INDEX = (
        '<a href="eAIPfiles/2026_006_03-SEP-2026/data/2026-09-03/html/index.html">x</a>'
        '<a href="eAIPfiles/2026_007_29-OCT-2026/data/2026-10-29/html/index.html">x</a>'
    )

    def test_supports(self):
        provider = LvLgsProvider({})
        self.assertTrue(provider.supports("EVRA"))
        self.assertFalse(provider.supports("EETN"))

    def test_edition_regex(self):
        found = LV_EDITION_RE.findall(self.INDEX)
        self.assertEqual(len(found), 2)

    def test_ad_page_url(self):
        provider = LvLgsProvider({})
        url = provider.ad_page_url(
            "https://ais.lgs.lv/eAIPfiles/2026_006_03-SEP-2026/data/2026-09-03/html/",
            "EVRA",
        )
        self.assertTrue(url.endswith("/eAIP/EV-AD-2.EVRA-en-GB.html"), url)

    def test_fetch(self):
        provider = LvLgsProvider({})

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if "aiseaip" in url:
                    return StubResponse(LvLgsTest.INDEX)
                return StubResponse(LvLgsTest.AD)

        charts = asyncio.run(provider.fetch(StubClient(), "EVRA"))
        self.assertEqual({c.source for c in charts}, {"lv_lgs"})
        self.assertTrue(charts)
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "EETN")), [])


class HuHcTest(unittest.TestCase):
    AD = """<table>
<tr><td><a href="../../graphics/eAIP/LH_AD_2_LHBP_ADC_en.pdf">../graphics/eAIP/LH_AD_2_LHBP_ADC_en.pdf</a></td></tr>
<tr><td><a href="../../graphics/eAIP/LH_AD_2_LHBP_SID_13L_en.pdf">../graphics/eAIP/LH_AD_2_LHBP_SID_13L_en.pdf</a></td></tr>
<tr><td><a href="../../graphics/eAIP/LH_AD_2_LHBP_ILS_OR_LOC_31R_en.pdf">../graphics/eAIP/LH_AD_2_LHBP_ILS_OR_LOC_31R_en.pdf</a></td></tr>
</table>"""
    FRAMESET = '<frame name="eAISContent" src="2026-09-03-AIRAC/html/LH-cover-en-HU.html"/>'
    INDEX = '<a href="./2026-09-03/">x</a><a href="./2026-11-26/">x</a>'

    def test_supports(self):
        provider = HuHcProvider({})
        self.assertTrue(provider.supports("LHBP"))
        self.assertFalse(provider.supports("LZIB"))

    def test_classify_name(self):
        self.assertEqual(HU_classify("LH_AD_2_LHBP_ADC_en.pdf"), ("ADC", ""))
        self.assertEqual(HU_classify("LH_AD_2_LHBP_SID_13L_en.pdf"), ("SID", "13L"))
        self.assertEqual(
            HU_classify("LH_AD_2_LHBP_ILS_OR_LOC_31R_en.pdf"), ("IAC", "31R")
        )
        self.assertEqual(HU_classify("LH_AD_2_LHBP_TAXI_ARR_en.pdf"), ("AGMC", "ARR"))
        self.assertEqual(HU_classify("junk.pdf"), ("", ""))

    def test_fetch(self):
        provider = HuHcProvider({})

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if url.rstrip("/").endswith("aip"):
                    return StubResponse(HuHcTest.INDEX)
                if url.endswith("LH-AD-2.LHBP-en-HU.html"):
                    return StubResponse(HuHcTest.AD)
                return StubResponse(HuHcTest.FRAMESET)

        charts = asyncio.run(provider.fetch(StubClient(), "LHBP"))
        self.assertEqual({c.source for c in charts}, {"hu_hc"})
        self.assertEqual({c.type for c in charts}, {"ADC", "SID", "IAC"})
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "LZIB")), [])


class KzAnsTest(unittest.TestCase):
    AD = """<table>
<tr><td>Aerodrome Chart - ICAO</td><td/></tr>
<tr><td><a href="../../graphics/eAIP/UAAA AD 2.24.1.pdf">../graphics/eAIP/UAAA AD 2.24.1.pdf</a></td></tr>
<tr><td>Standard Departure Chart Instrument (SID) RWY 05R/L ICAO</td><td/></tr>
<tr><td><a href="../../graphics/eAIP/UAAA AD 2.24.7-1.pdf">../graphics/eAIP/UAAA AD 2.24.7-1.pdf</a></td></tr>
<tr><td>Instrument Approach Chart - ICAO RWY 23L</td><td/></tr>
<tr><td><a href="../../graphics/eAIP/UAAA AD 2.24.11-1.pdf">../graphics/eAIP/UAAA AD 2.24.11-1.pdf</a></td></tr>
</table>"""
    INDEX = (
        '<a href="https://www.ans.kz/AIP/eAIP/2026-10-01-AIRAC/">x</a>'
        '<a href="https://www.ans.kz/AIP/eAIP/2026-10-29-AIRAC/">x</a>'
    )

    def test_supports(self):
        provider = KzAnsProvider({})
        self.assertTrue(provider.supports("UAAA"))
        self.assertFalse(provider.supports("UGTB"))

    def test_ad_page_url(self):
        provider = KzAnsProvider({})
        url = provider.ad_page_url("https://www.ans.kz/AIP/eAIP/2026-10-01-AIRAC/html/", "UAAA")
        self.assertEqual(
            url, "https://www.ans.kz/AIP/eAIP/2026-10-01-AIRAC/html/eAIP/UA-AD-2.UAAA-en-GB.html"
        )

    def test_parse_pairs_description_with_following_link(self):
        provider = KzAnsProvider({})
        ad_url = "https://www.ans.kz/AIP/eAIP/2026-10-01-AIRAC/html/eAIP/UA-AD-2.UAAA-en-GB.html"
        charts = provider._parse(KzAnsTest.AD, ad_url, "UAAA")
        self.assertEqual({c.type for c in charts}, {"ADC", "SID", "IAC"})
        sid = next(c for c in charts if c.type == "SID")
        self.assertEqual(sid.runway, "05R")

    def test_fetch(self):
        provider = KzAnsProvider({})

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if url.endswith("/en/ais/eaip"):
                    return StubResponse(KzAnsTest.INDEX)
                if url.endswith("UA-AD-2.UAAA-en-GB.html"):
                    return StubResponse(KzAnsTest.AD)
                return StubResponse("")

        charts = asyncio.run(provider.fetch(StubClient(), "UAAA"))
        self.assertEqual({c.source for c in charts}, {"kz_ans"})
        self.assertEqual({c.type for c in charts}, {"ADC", "SID", "IAC"})
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "UGTB")), [])


class GeAirnavTest(unittest.TestCase):
    AD = """<table>
<tr><td>Aerodrome Chart - ICAO</td><td><a href="../../graphics/eAIP/UG-AD-2-UGTB-Aerodrome-chart-ICAO.pdf">x.pdf</a></td></tr>
<tr><td>Standard Instrument Departure RWY 13</td><td><a href="../../graphics/eAIP/UG-AD-2-UGTB-SID-RWY-13.pdf">x.pdf</a></td></tr>
</table>"""
    HISTORY = (
        '<a href="2026-04-16-000000/html/index-en-GB.html">x</a>'
        '<a href="2026-07-09-000000/html/index-en-GB.html">x</a>'
        '<a href="2026-11-26-000000/html/index-en-GB.html">x</a>'
    )

    def test_supports(self):
        provider = GeAirnavProvider({})
        self.assertTrue(provider.supports("UGTB"))
        self.assertFalse(provider.supports("UAAA"))

    def test_ad_page_url_uses_dash_glue(self):
        provider = GeAirnavProvider({})
        url = provider.ad_page_url("https://airnav.ge/eaip/2026-07-09-000000/html/", "UGTB")
        self.assertEqual(
            url, "https://airnav.ge/eaip/2026-07-09-000000/html/eAIP/UG-AD-2-UGTB-en-GB.html"
        )

    def test_fetch(self):
        provider = GeAirnavProvider({})

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if url.endswith("history-en-GB.html"):
                    return StubResponse(GeAirnavTest.HISTORY)
                if url.endswith("UG-AD-2-UGTB-en-GB.html"):
                    return StubResponse(GeAirnavTest.AD)
                return StubResponse("")

        charts = asyncio.run(provider.fetch(StubClient(), "UGTB"))
        self.assertEqual({c.source for c in charts}, {"ge_airnav"})
        self.assertEqual({c.type for c in charts}, {"ADC", "SID"})
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "UAAA")), [])


class BaBhansaTest(unittest.TestCase):
    AD = """<table>
<tr><td>LQSA AD 2.24.01-1</td><td>Aerodrome Chart - ICAO</td></tr>
<tr><td><a href="../../graphics/eAIP/LQSA AD 2.24.01-1_Aerodrome_Chart.pdf">x.pdf</a></td></tr>
<tr><td>LQSA AD 2.24.07-1</td><td>Standard Departure Chart Instrument (SID) RWY 12</td></tr>
<tr><td><a href="../../graphics/eAIP/LQSA AD 2.24.07-1_SID_RWY_12.pdf">x.pdf</a></td></tr>
</table>"""
    UPDATES = (
        '[{"effectiveDate": "26 NOV 2026"},'
        ' {"effectiveDate": "01 OCT 2026"},'
        ' {"effectiveDate": "06 AUG 2026"}]'
    )

    def test_supports(self):
        provider = BaBhansaProvider({})
        self.assertTrue(provider.supports("LQSA"))
        self.assertFalse(provider.supports("UGTB"))

    def test_ad_page_url_uses_dot_glue(self):
        provider = BaBhansaProvider({})
        url = provider.ad_page_url("https://eaip.bhansa.gov.ba/2026-10-01-AIRAC/html/", "LQSA")
        self.assertEqual(
            url, "https://eaip.bhansa.gov.ba/2026-10-01-AIRAC/html/eAIP/LQ-AD-2.LQSA-en-GB.html"
        )

    def test_fetch(self):
        provider = BaBhansaProvider({})

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if url.endswith("updates.json"):
                    return StubResponse(BaBhansaTest.UPDATES)
                if url.endswith("LQ-AD-2.LQSA-en-GB.html"):
                    return StubResponse(BaBhansaTest.AD)
                return StubResponse("")

        charts = asyncio.run(provider.fetch(StubClient(), "LQSA"))
        self.assertEqual({c.source for c in charts}, {"ba_bhansa"})
        self.assertEqual({c.type for c in charts}, {"ADC", "SID"})
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "UGTB")), [])


class AlAlbcontrolTest(unittest.TestCase):
    AD = """<table>
<tr><td>Aerodrome Chart (ADC) - ICAO</td></tr>
<tr><td><a href="../../graphics/eAIP/ADC2026012913045409830000.pdf">x.pdf</a></td></tr>
<tr><td>Standard Departure Chart - Instrument (SID) RWY 16</td></tr>
<tr><td><a href="../../graphics/eAIP/SID2026012913045409830001.pdf">x.pdf</a></td></tr>
</table>"""
    INDEX = (
        '<a href="https://www.albcontrol.al/al/aip/01-OCT-2026-A/2026-10-01-AIRAC/html">x</a>'
        '<a href="https://www.albcontrol.al/al/aip/26-NOV-2026-A/2026-11-26-AIRAC/html">x</a>'
    )

    def test_supports(self):
        provider = AlAlbcontrolProvider({})
        self.assertTrue(provider.supports("LATI"))
        self.assertFalse(provider.supports("LQSA"))

    def test_ad_page_url(self):
        provider = AlAlbcontrolProvider({})
        url = provider.ad_page_url(
            "https://www.albcontrol.al/al/aip/01-OCT-2026-A/2026-10-01-AIRAC/html/", "LATI"
        )
        self.assertEqual(
            url,
            "https://www.albcontrol.al/al/aip/01-OCT-2026-A/2026-10-01-AIRAC/html/eAIP/LA-AD-2.LATI-en-GB.html",
        )

    def test_fetch(self):
        provider = AlAlbcontrolProvider({})

        class StubResponse:
            status_code = 200

            def __init__(self, text):
                self.text = text

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if url.endswith("/aip/"):
                    return StubResponse(AlAlbcontrolTest.INDEX)
                if url.endswith("LA-AD-2.LATI-en-GB.html"):
                    return StubResponse(AlAlbcontrolTest.AD)
                return StubResponse("")

        charts = asyncio.run(provider.fetch(StubClient(), "LATI"))
        self.assertEqual({c.source for c in charts}, {"al_albcontrol"})
        self.assertEqual({c.type for c in charts}, {"ADC", "SID"})
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "LQSA")), [])


class KwDgcaTest(unittest.TestCase):
    PAGE = """<a href="https://dgcawebappstg.blob.core.windows.net/upload/AIPItemSub/live/536/AD%20OKKK-17.pdf">Download PDF</a>
<a href="https://dgcawebappstg.blob.core.windows.net/upload/AIPItemSub/live/540/AD%202.OKKK-23%20RWY%2015R-33L%20AERODROME%20OBSTACLE%20CHART%20-%20ICAO%20TYPE%20A.pdf">Download PDF</a>
<a href="https://dgcawebappstg.blob.core.windows.net/upload/AIPItemSub/live/557/AD%202.OKKK-57%20INSTRUMENT%20APPROACH%20CHART%20%E2%80%94%20ICAO%20ILS%20RWY%2034%20CAT%20I_II.pdf">Download PDF</a>
<a href="https://dgcawebappstg.blob.core.windows.net/upload/AIPItemSub/live/577/AD%202.OKKK-77%20VISUAL%20APPROACH%20CHART.pdf">Download PDF</a>"""

    def test_supports(self):
        provider = KwDgcaProvider({})
        self.assertTrue(provider.supports("OKKK"))
        self.assertFalse(provider.supports("LTFM"))

    def test_parse_classifies_and_extracts_runway(self):
        provider = KwDgcaProvider({})
        charts = provider._parse(KwDgcaTest.PAGE, "OKKK")
        types = {c.type for c in charts}
        self.assertEqual(types, {"AOC", "IAC", "VAC"})
        iac = next(c for c in charts if c.type == "IAC")
        self.assertEqual(iac.runway, "34")

    def test_fetch(self):
        provider = KwDgcaProvider({})

        class StubResponse:
            status_code = 200
            text = KwDgcaTest.PAGE

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                return StubResponse()

        charts = asyncio.run(provider.fetch(StubClient(), "OKKK"))
        self.assertEqual({c.source for c in charts}, {"kw_dgca"})
        self.assertIn("IAC", {c.type for c in charts})
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "LTFM")), [])


class HkCadTest(unittest.TestCase):
    def test_supports(self):
        provider = HkCadProvider({})
        self.assertTrue(provider.supports("VHHH"))
        self.assertFalse(provider.supports("WSSS"))


class XkKansTest(unittest.TestCase):
    PAGE = """<h3><span class="T2_default">STANDARD_DEPARTURE_CHART_INSTRUMENT_SID_ICAO_RWY17_KUKAD1B</span>
<a class="ulink" href="../documents/Root_WePub/Charts/AD/BKPR AD 2/SID.pdf">PDF</a></h3>
<h3><span class="T2_default">iac_ILS_Z_or_LOC_Z_RWY_17</span>
<a class="ulink" href="../documents/Root_WePub/Charts/AD/BKPR AD 2/IAC.pdf">PDF</a></h3>
<h3><span class="T2_default">CODES_HOLDING</span>
<a class="ulink" href="../documents/Root_WePub/Charts/AD/BKPR AD 2/CODES.pdf">PDF</a></h3>"""

    def test_supports(self):
        provider = XkKansProvider({})
        self.assertTrue(provider.supports("BKPR"))
        self.assertFalse(provider.supports("LATI"))

    def test_parse_classifies_skips_codes_and_extracts_runway(self):
        provider = XkKansProvider({})
        charts = provider._parse(
            XkKansTest.PAGE,
            "https://www.kans-ks.org/eAIP/2026-10-01/eAIP/BK-AD 2 BKPR-en-GB.html",
            "BKPR",
        )
        self.assertEqual({c.type for c in charts}, {"SID", "IAC"})
        self.assertEqual({c.source for c in charts}, {"xk_kans"})
        self.assertEqual({c.runway for c in charts}, {"17"})
        self.assertNotIn("CODES", " ".join(c.name for c in charts))


class IsAviansTest(unittest.TestCase):
    PAGE = """<span class="T2_default" space="preserve">BIKF RNAV STAR RWY 01 (East)</span>
<a class="ulink" href="../documents/Root_WePub/Rep_ISAVIA/Charts/AD/BIKF/PART_5/BIKF_5_RNAV_STAR_RWY_01.pdf">PDF</a>
<span class='T2_default'>BIKF RNAV STAR RWY 01 - Recommended Coding Tables</span>
<a href='../documents/Root_WePub/Rep_ISAVIA/Charts/AD/BIKF/PART_5/BIKF_5_coding.pdf'>PDF</a>
<span class="T2_default">BIKF Aerodrome Chart - ICAO</span>
<a href="../documents/Root_WePub/Rep_ISAVIA/Charts/AD/BIKF/PART_2/BIKF_2_Aerodrome_Chart.pdf">PDF</a>"""

    def test_supports(self):
        provider = IsAviansProvider({})
        self.assertTrue(provider.supports("BIKF"))
        self.assertFalse(provider.supports("BKPR"))

    def test_parse_classifies_skips_data_tables_and_extracts_runway(self):
        provider = IsAviansProvider({})
        charts = provider._parse(
            IsAviansTest.PAGE,
            "https://eaip.avians.is/A_09-2026_2026_10_01/eAIP/BI-AD%20BIKF%20KEFLAV%C3%8DK%20-%20KEFLAVIK%205-en-GB.html",
            "BIKF",
        )
        self.assertEqual({c.type for c in charts}, {"STAR", "ADC"})
        star = next(c for c in charts if c.type == "STAR")
        self.assertEqual(star.runway, "01")
        self.assertEqual({c.source for c in charts}, {"is_avians"})
        self.assertNotIn("coding", " ".join(c.name for c in charts).lower())

    def test_ad_pages_maps_icao_and_deduplicates(self):
        provider = IsAviansProvider({})
        menu = (
            "<a href='BI-AD BIKF KEFLAVÍK - KEFLAVIK 5-en-GB.html#AD-1'>en</a>"
            "<a href='BI-AD BIKF KEFLAVÍK - KEFLAVIK 5-en-GB.html#AD-2'>en</a>"
            "<a href='BI-AD BIAR AKUREYRI - AKUREYRI 1-en-GB.html#AD-3'>en</a>"
        )
        pages = provider._ad_pages(menu, "https://eaip.avians.is/A_09-2026_2026_10_01/", "BIKF")
        self.assertEqual(len(pages), 1)
        self.assertIn("BI-AD%20BIKF", pages[0])
        self.assertTrue(pages[0].endswith("5-en-GB.html"))


class MnAisTest(unittest.TestCase):
    PAGE = """<div id="ZMUB-AD-2.24"><h4 class="Title"><span class="Numbering">ZMUB AD 2.24</span> Charts related to aerodrome</h4><table><thead><tr><th> </th><th><p>Page</p></th></tr></thead><tbody>
<tr><td><p>Aerodrome Chart-ICAO</p></td><td><a href="../../graphics/577990.pdf">AD 2-ZMUB-2-1</a></td></tr>
<tr><td><p>Standard Departure Chart-Instrument (SID)-ICAO (VOR/DME RWY 32)</p></td><td><a href="../../graphics/575278.pdf">AD 2-ZMUB-9-1</a></td></tr>
<tr><td><p>Conversion table (SID) (VOR/DME RWY 32)</p></td><td><a href="../../graphics/575279.pdf">AD 2-ZMUB-9-2</a></td></tr>
<tr><td><p>Aerodrome Chart-ICAO</p></td><td><a href="../../graphics/402868.pdf">AD 2-ZMUB-2-2</a></td></tr>
</tbody></table></div>"""

    def test_supports(self):
        provider = MnAisProvider({})
        self.assertTrue(provider.supports("ZMUB"))
        self.assertFalse(provider.supports("LYBE"))

    def test_ad_page_url(self):
        provider = MnAisProvider({})
        url = provider.ad_page_url(
            "https://ais.mn/files/aip/eAIP/valid/html/",
            "ZMUB",
        )
        self.assertTrue(url.endswith("eAIP/ZM-AD-2.ZMUB-en-MN.html"))

    def test_parse_skips_conversion_tables_and_disambiguates_duplicates(self):
        provider = MnAisProvider({})
        charts = provider._parse(
            MnAisTest.PAGE,
            "https://ais.mn/files/aip/eAIP/valid/html/eAIP/ZM-AD-2.ZMUB-en-MN.html",
            "ZMUB",
        )
        self.assertEqual({c.type for c in charts}, {"ADC", "SID"})
        self.assertEqual(len(charts), 3)
        self.assertEqual({c.source for c in charts}, {"mn_ais"})
        self.assertEqual({c.runway for c in charts if c.type == "SID"}, {"32"})
        names = [c.name for c in charts]
        self.assertTrue(any("AD 2-ZMUB-2-2" in n for n in names))


class RsSmatsaTest(unittest.TestCase):
    PAGE = """<h4 class="Title"><span class="Numbering">LYPG AD 2.24</span>
Aeronautical charts related to an aerodrome</h4>
<table><tbody>
<tr><td class="AD-2-24TableC1">Aerodrome Chart – ICAO</td><td/></tr>
<tr><td><div class="graphic-box"><a href="../../graphics/7081226_LY_AD_2_LYPG_01-1-1_en.pdf">pdf</a></div></td></tr>
<tr><td rowspan="2">Aircraft Parking/Docking Chart – ICAO</td><td/></tr>
<tr><td><div class="graphic-box"><a href="../../graphics/7063720_LY_AD_2_LYPG_02-1-1_en.pdf">pdf</a></div></td></tr>
<tr><td rowspan="2">Standard Departure Chart – Instrument – ICAO (RWY 18)</td><td/></tr>
<tr><td><div class="graphic-box"><a href="../../graphics/6877816_LY_AD_2_LYPG_08-1-1_en.pdf">pdf</a></div></td></tr>
<tr><td><div class="graphic-box"><a href="../../graphics/6877816_LY_AD_2_LYPG_08-1-1_en.pdf">dup</a></div></td></tr>
</tbody></table>"""

    def test_supports(self):
        provider = RsSmatsaProvider({})
        self.assertTrue(provider.supports("LYBE"))
        self.assertTrue(provider.supports("LYPG"))
        self.assertFalse(provider.supports("BKPR"))

    def test_ad_page_url(self):
        provider = RsSmatsaProvider({})
        url = provider.ad_page_url(
            "https://www.smatsa.rs/upload/aip/published/01-Oct-2026-A/2026-10-01-AIRAC/html/",
            "LYPG",
        )
        self.assertTrue(url.endswith("eAIP/LY-AD-2.LYPG-en-GB.html"))

    def test_parse_uses_titles_from_previous_row_and_deduplicates(self):
        provider = RsSmatsaProvider({})
        charts = provider._parse(
            RsSmatsaTest.PAGE,
            "https://www.smatsa.rs/upload/aip/published/01-Oct-2026-A/2026-10-01-AIRAC/html/eAIP/LY-AD-2.LYPG-en-GB.html",
            "LYPG",
        )
        self.assertEqual({c.type for c in charts}, {"ADC", "PDC", "SID"})
        self.assertEqual(len(charts), 3)
        self.assertEqual({c.source for c in charts}, {"rs_smatsa"})
        sid = next(c for c in charts if c.type == "SID")
        self.assertEqual(sid.runway, "18")
        self.assertIn("Standard Departure", sid.name)
        self.assertTrue(sid.url.endswith("08-1-1_en.pdf"))


class AmArmatsTest(unittest.TestCase):
    PAGE = """<div class="Figure"><span class="Figure-title">
<del class=" AmdtDeletedAIRAC">Standard Departure Chart - SID RWY 08</del>
<ins class=" AmdtInsertedAIRAC">Standard Departure Chart - Instrument (SID) - ICAO RNAV RWY 26</ins>
</span><div class="graphic-box center AmdtDeletedAIRAC">
<a href="../../graphics/OLD.pdf">old</a></div>
<div class="graphic-box center AmdtInsertedAIRAC">
<a href="../../graphics/NEW.pdf">new</a></div></div>
<div class="Figure"><span class="Figure-title">Instrument Approach Chart — ICAO ILS/DME RWY 08</span>
<div class="graphic-box center"><a href="../../graphics/IAC.pdf">iac</a></div></div>
<div class="Figure"><span class="Figure-title">Standard Arrival Route - RNAV RWY 08 (Waypoint Data/List)</span>
<div class="graphic-box center"><a href="../../graphics/WP.pdf">wp</a></div></div>"""

    def test_supports(self):
        provider = AmArmatsProvider({})
        self.assertTrue(provider.supports("UDYZ"))
        self.assertFalse(provider.supports("BKPR"))

    def test_parse_uses_inserted_title_and_link(self):
        provider = AmArmatsProvider({})
        charts = provider._parse(
            AmArmatsTest.PAGE,
            "https://armats.am/wp-content/uploads/html-uploads/02-26-09JUL2026/html/eAIP/UD-AD-2.UDYZ-en-GB.html",
            "UDYZ",
        )
        self.assertEqual({c.type for c in charts}, {"SID", "IAC"})
        self.assertEqual({c.runway for c in charts}, {"26", "08"})
        self.assertEqual({c.source for c in charts}, {"am_armats"})
        urls = {c.url for c in charts}
        self.assertTrue(any(u.endswith("NEW.pdf") for u in urls))
        self.assertFalse(any(u.endswith("OLD.pdf") for u in urls))
        self.assertFalse(any(u.endswith("WP.pdf") for u in urls))


class CoAerocivilTest(unittest.TestCase):
    INDEX = '<a href="A 73-26_2026_10_01\\index.html">A 73-26</a>'
    MENU = (
        "<a href='AD 2 SKUC - ARAUCA - SANTIAGO PEREZ QUIROZ-es-CO.html#x'>es</a>"
        "<a href='AD 2 SKUC - ARAUCA - SANTIAGO PEREZ QUIROZ-en-US.html#x'>en</a>"
        "<a href='AD 2 SKBO - BOGOTA - EL DORADO-en-US.html#y'>en</a>"
    )
    AD = """<table>
<tr id="1"><td>Aerodrome Heliport Chart - ICAO</td>
 <td><a class="ulink" href="../documents/Root_WePub/Colombia/CHARTS/AD/SKUC/02 SKUC_ADC.pdf">P</a></td></tr>
<tr id="2"><td>Standard Instrument Departure Chart - ICAO - RWY 11</td>
 <td><a href="../documents/Root_WePub/Colombia/CHARTS/AD/SKUC/03 SKUC_SID_1_RWY_11.pdf">P</a></td></tr>
<tr id="3"><td>Instrument Approach Chart - ICAO - RWY 29 - RNP</td>
 <td><a href="../documents/Root_WePub/Colombia/CHARTS/AD/SKUC/10 SKUC_IAC_3_RNP_RWY_29.pdf">P</a></td></tr>
<tr id="4"><td>Control zone - ICAO</td>
 <td><a href="../documents/Root_WePub/Colombia/CHARTS/AD/SKUC/01 SKUC_CTR.pdf">P</a></td></tr>
</table>"""

    AD_URL = (
        "https://eaip-colombia.atnaerocivil.gov.co/eaip/A%2073-26_2026_10_01/"
        "eAIP/AD 2 SKUC - ARAUCA - SANTIAGO PEREZ QUIROZ-en-US.html"
    )

    def test_parse_menu_prefers_english(self):
        menu = parse_co_menu(self.MENU)
        self.assertEqual(menu["SKUC"], "AD 2 SKUC - ARAUCA - SANTIAGO PEREZ QUIROZ-en-US.html")
        self.assertEqual(menu["SKBO"], "AD 2 SKBO - BOGOTA - EL DORADO-en-US.html")

    def test_parse_ad_page(self):
        charts = parse_co_page(self.AD, self.AD_URL, "SKUC")
        by_type = {c.type: c for c in charts}
        self.assertEqual(set(by_type), {"ADC", "SID", "IAC"})
        self.assertEqual(by_type["ADC"].name, "Aerodrome Heliport Chart - ICAO")
        self.assertEqual(
            by_type["SID"].url,
            "https://eaip-colombia.atnaerocivil.gov.co/eaip/A%2073-26_2026_10_01/"
            "documents/Root_WePub/Colombia/CHARTS/AD/SKUC/03 SKUC_SID_1_RWY_11.pdf",
        )
        self.assertEqual(extract_runway(by_type["SID"].name), "11")
        self.assertEqual(extract_runway(by_type["IAC"].name), "29")
        self.assertTrue(all(c.source == "co_aerocivil" for c in charts))

    def test_supports(self):
        provider = CoAerocivilProvider({})
        self.assertTrue(provider.supports("SKBO"))
        self.assertTrue(provider.supports("SKUC"))
        self.assertFalse(provider.supports("SCEL"))
        self.assertFalse(provider.supports("SPJC"))

    def test_fetch_discovers_root_and_caches(self):
        calls = {"index": 0, "menu": 0, "page": 0}

        class StubResponse:
            def __init__(self, text, url):
                self.status_code = 200
                self.text = text
                self.url = url

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if url.endswith("/eaip/"):
                    calls["index"] += 1
                    return StubResponse(CoAerocivilTest.INDEX, url)
                if url.endswith("menu.html"):
                    calls["menu"] += 1
                    return StubResponse(CoAerocivilTest.MENU, url)
                calls["page"] += 1
                return StubResponse(CoAerocivilTest.AD, url)

        provider = CoAerocivilProvider({})
        charts = asyncio.run(provider.fetch(StubClient(), "SKUC"))
        self.assertEqual({c.type for c in charts}, {"ADC", "SID", "IAC"})
        self.assertEqual(calls["index"], 1)
        self.assertEqual(calls["menu"], 1)
        self.assertEqual(calls["page"], 1)
        asyncio.run(provider.fetch(StubClient(), "SKUC"))
        self.assertEqual(calls["page"], 1)
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "SCEL")), [])


class EsEnaireTest(unittest.TestCase):
    INDEX = """<table>
<tr class="undefined">
 <td class="id" onclick="openEnlace('contenido_AIP/AD/AD2/LEMD/LE_AD_2_LEMD_ADC_1_en.pdf');">AD 2 LEMD ADC 1</td>
 <td></td>
 <td><a href="contenido_AIP/AD/AD2/LEMD/LE_AD_2_LEMD_ADC_1_en.pdf">pdf</a></td>
</tr>
<tr class="undefined">
 <td class="id" onclick="openEnlace('contenido_AIP/AD/AD2/LEMD/LE_AD_2_LEMD_GMC_1_en.pdf');">AD 2 LEMD GMC 1</td>
 <td><a href="contenido_AIP/AD/AD2/LEMD/LE_AD_2_LEMD_GMC_1_en.pdf">pdf</a></td>
</tr>
<tr class="undefined">
 <td class="id" onclick="openEnlace('contenido_AIP/AD/AD2/LEMD/LE_AD_2_LEMD_IAC_1_en.pdf');">AD 2 LEMD IAC 1</td>
 <td><a href="contenido_AIP/AD/AD2/LEMD/LE_AD_2_LEMD_IAC_1_en.pdf">pdf</a></td>
</tr>
<tr class="undefined">
 <td>AD 2 LEMD Aerodrome data</td>
 <td><a href="contenido_AIP/AD/AD2/LEMD/LE_AD_2_LEMD_en.pdf">pdf</a></td>
</tr>
</table>"""
    BASE = "https://aip.enaire.es/AIP/AIP-en.html"

    def test_parse_index(self):
        index = parse_es_index(self.INDEX, self.BASE)
        self.assertEqual(set(index), {"LEMD"})
        by_type = {c["type"]: c for c in index["LEMD"]}
        self.assertEqual(set(by_type), {"ADC", "AGMC", "IAC"})
        self.assertEqual(by_type["ADC"]["name"], "ADC 1")
        self.assertEqual(
            by_type["ADC"]["url"],
            "https://aip.enaire.es/AIP/contenido_AIP/AD/AD2/LEMD/LE_AD_2_LEMD_ADC_1_en.pdf",
        )
        # The aerodrome data sheet (no chart token) is ignored.
        self.assertEqual(len(index["LEMD"]), 3)

    def test_supports(self):
        provider = EsEnaireProvider({})
        self.assertTrue(provider.supports("LEMD"))
        self.assertTrue(provider.supports("GCLP"))
        self.assertFalse(provider.supports("LFPG"))
        self.assertFalse(provider.supports("LECO".replace("LE", "LX")))

    def test_fetch_uses_stub_client_and_caches(self):
        calls = {"n": 0}

        class StubResponse:
            status_code = 200
            text = EsEnaireTest.INDEX

            def __init__(self):
                self.url = EsEnaireTest.BASE

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                calls["n"] += 1
                return StubResponse()

        provider = EsEnaireProvider({})
        charts = asyncio.run(provider.fetch(StubClient(), "LEMD"))
        self.assertEqual({c.type for c in charts}, {"ADC", "AGMC", "IAC"})
        self.assertTrue(all(c.source == "es_enaire" for c in charts))
        asyncio.run(provider.fetch(StubClient(), "LEMD"))
        self.assertEqual(calls["n"], 1)
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "LFPG")), [])


class AuAirservicesTest(unittest.TestCase):
    LANDING = (
        '<a href="aip.asp?pg=40&amp;vdate=03SEP2026&amp;ver=1">ERSA</a>'
        '<a href="aip.asp?pg=40&amp;vdate=26NOV2026&amp;ver=2">ERSA</a>'
    )
    INDEX = """<table>
<tr valign="top"><td>ABRA MINE</td>
 <td>[<a href="/aip/current/ersa/FAC_YABR_03SEP2026.pdf">FAC</a>]</td>
 <td>[<a href="/aip/current/ersa/RDS_YABR_03SEP2026.pdf">RDS</a>]</td></tr>
<tr valign="top"><td>SYDNEY/KINGSFORD SMITH</td>
 <td>[<a href="/aip/current/ersa/FAC_YSSY_03SEP2026.pdf">FAC</a>]</td>
 <td>[<a href="/aip/current/ersa/RDS_YSSY_03SEP2026.pdf">RDS</a>]</td></tr>
</table>"""

    def test_parse_cycles_and_select(self):
        cycles = parse_cycles(self.LANDING)
        self.assertEqual(cycles, ["03SEP2026", "26NOV2026"])
        self.assertEqual(select_cycle(cycles, "2026-10-19"), "03SEP2026")
        self.assertEqual(select_cycle(cycles, "2026-12-01"), "26NOV2026")
        self.assertEqual(select_cycle(cycles, "2026-01-01"), "03SEP2026")
        self.assertIsNone(select_cycle([], "2026-10-19"))

    def test_parse_ersa_index(self):
        index = parse_ersa_index(self.INDEX)
        self.assertEqual(set(index), {"YABR", "YSSY"})
        self.assertEqual(index["YSSY"]["name"], "SYDNEY/KINGSFORD SMITH")
        self.assertEqual(
            index["YSSY"]["fac"],
            "https://www.airservicesaustralia.com/aip/current/ersa/FAC_YSSY_03SEP2026.pdf",
        )
        self.assertEqual(
            index["YSSY"]["rds"],
            "https://www.airservicesaustralia.com/aip/current/ersa/RDS_YSSY_03SEP2026.pdf",
        )

    def test_supports(self):
        provider = AuAirservicesProvider({})
        self.assertTrue(provider.supports("YSSY"))
        self.assertTrue(provider.supports("YPAD"))
        self.assertFalse(provider.supports("NZAA"))
        self.assertFalse(provider.supports("EGLL"))

    def test_fetch_uses_stub_client_and_caches(self):
        calls = {"landing": 0, "index": 0}

        class StubResponse:
            def __init__(self, text, url):
                self.status_code = 200
                self.text = text
                self.url = url

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if "pg=10" in url:
                    calls["landing"] += 1
                    return StubResponse(AuAirservicesTest.LANDING, url)
                calls["index"] += 1
                return StubResponse(AuAirservicesTest.INDEX, url)

        provider = AuAirservicesProvider({})
        charts = asyncio.run(provider.fetch(StubClient(), "YSSY"))
        by_type = {c.type: c for c in charts}
        self.assertEqual(set(by_type), {"ADC", "OTHER"})
        self.assertEqual(by_type["ADC"].name, "ERSA FAC - SYDNEY/KINGSFORD SMITH")
        self.assertTrue(all(c.source == "au_airservices" for c in charts))
        self.assertEqual(calls["landing"], 1)
        self.assertEqual(calls["index"], 1)
        asyncio.run(provider.fetch(StubClient(), "YSSY"))
        self.assertEqual(calls["index"], 1)
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "NZAA")), [])


class UkNatsTest(unittest.TestCase):
    LISTING = (
        '<a href="https://www.aurora.nats.co.uk/htmlAIP/Publications/'
        '2020-01-02-AIRAC/html/index-en-GB.html">eAIP</a>'
        '<a href="https://www.aurora.nats.co.uk/htmlAIP/Publications/'
        '2999-12-31-AIRAC/html/index-en-GB.html">future</a>'
    )
    AD = """<table>
<tr><td><p>AERODROME CHART - ICAO</p></td></tr>
<tr><td><a href="../../graphics/487994.pdf">AD 2.EGLL-2-1</a><span>meta</span></td></tr>
<tr><td><p>STANDARD DEPARTURE CHART - INSTRUMENT (SID) RWY 09R/L RWY 27R/L CPT 5J - ICAO</p></td></tr>
<tr><td><a href="../../graphics/475382.pdf">AD 2.EGLL-6-1</a></td></tr>
<tr><td><p>INSTRUMENT APPROACH CHART ILS/DME I-AA RWY 09L - ICAO</p></td></tr>
<tr><td><a href="../../graphics/505220.pdf">AD 2.EGLL-8-1</a></td></tr>
<tr><td><p>AIRCRAFT GROUND MOVEMENT/PARKING/DOCKING - TERMINAL 5 CHART - ICAO</p></td></tr>
<tr><td><a href="../../graphics/487998.pdf">AD 2.EGLL-2-4</a></td></tr>
</table>"""
    INDEX_URL = (
        "https://www.aurora.nats.co.uk/htmlAIP/Publications/"
        "2026-10-01-AIRAC/html/index-en-GB.html"
    )
    AD_URL = AD_PAGE = (
        "https://www.aurora.nats.co.uk/htmlAIP/Publications/"
        "2026-10-01-AIRAC/html/eAIP/EG-AD-2.EGLL-en-GB.html"
    )

    def test_parse_publications_and_select(self):
        pubs = parse_publications(self.LISTING)
        self.assertEqual(set(pubs), {"2020-01-02", "2999-12-31"})
        self.assertEqual(
            select_publication(pubs, "2026-10-19"),
            pubs["2020-01-02"],
        )
        self.assertEqual(select_publication(pubs, "2019-01-01"), pubs["2020-01-02"])
        self.assertIsNone(select_publication({}, "2026-10-19"))

    def test_classify_uk(self):
        self.assertEqual(classify_uk("AERODROME CHART - ICAO"), "ADC")
        self.assertEqual(classify_uk("AIRCRAFT GROUND MOVEMENT/ALL TAXIWAYS CHART - ICAO"), "AGMC")
        self.assertEqual(
            classify_uk("AIRCRAFT GROUND MOVEMENT/PARKING/DOCKING - TERMINAL 5 CHART - ICAO"),
            "PDC",
        )
        self.assertEqual(classify_uk("STANDARD DEPARTURE CHART - INSTRUMENT (SID) RWY 09R/L - ICAO"), "SID")
        self.assertEqual(
            classify_uk("RNAV1 (DME/DME or GNSS) STANDARD ARRIVAL CHART - INSTRUMENT (STAR) OTMET 1H - ICAO"),
            "STAR",
        )
        self.assertEqual(classify_uk("INSTRUMENT APPROACH CHART ILS/DME I-AA RWY 09L - ICAO"), "IAC")
        self.assertEqual(classify_uk("ATC SURVEILLANCE MINIMUM ALTITUDE CHART - ICAO"), "OTHER")
        self.assertEqual(classify_uk("STANDARD INSTRUMENT ARRIVAL CODING TABLES OTMET 1H"), "OTHER")

    def test_runway_from_title(self):
        self.assertEqual(
            runway_from_title("GROUND MOVEMENT CHART - HOLDING AREAS for RUNWAY 27R - ICAO"),
            "27R",
        )
        self.assertEqual(runway_from_title("INSTRUMENT APPROACH CHART ILS/DME I-AA RWY 09L - ICAO"), "09L")
        self.assertEqual(
            runway_from_title("STANDARD DEPARTURE CHART - INSTRUMENT (SID) RWY 09R/L RWY 27R/L X - ICAO"),
            "",
        )
        self.assertEqual(runway_from_title("RNP RWY 09L/R and 27L/R"), "")
        self.assertEqual(runway_from_title("AERODROME CHART - ICAO"), "")

    def test_parse_ad_page(self):
        charts = parse_uk_ad_page(self.AD, self.AD_URL)
        by_type = {c.type: c for c in charts}
        self.assertEqual(set(by_type), {"ADC", "SID", "IAC", "PDC"})
        self.assertEqual(by_type["ADC"].name, "AERODROME CHART - ICAO")
        self.assertEqual(
            by_type["ADC"].url,
            "https://www.aurora.nats.co.uk/htmlAIP/Publications/"
            "2026-10-01-AIRAC/graphics/487994.pdf",
        )
        self.assertEqual(by_type["IAC"].runway, "09L")
        self.assertEqual(by_type["SID"].runway, "")
        self.assertTrue(all(c.source == "uk_nats" for c in charts))

    def test_supports(self):
        provider = UkNatsProvider({})
        self.assertTrue(provider.supports("EGLL"))
        self.assertTrue(provider.supports("EGPH"))
        self.assertFalse(provider.supports("LFPG"))
        self.assertFalse(provider.supports("EIDW"))

    def test_fetch_uses_stub_client_and_caches(self):
        calls = {"listing": 0, "page": 0}

        class StubResponse:
            def __init__(self, text, url):
                self.status_code = 200
                self.text = text
                self.url = url

        class StubClient:
            async def get(inner, url, headers=None, timeout=None):
                if "nats-uk.ead-it.com" in url:
                    calls["listing"] += 1
                    return StubResponse(UkNatsTest.LISTING, url)
                calls["page"] += 1
                return StubResponse(UkNatsTest.AD, url)

        provider = UkNatsProvider({})
        charts = asyncio.run(provider.fetch(StubClient(), "EGLL"))
        self.assertEqual({c.type for c in charts}, {"ADC", "SID", "IAC", "PDC"})
        self.assertEqual(calls["listing"], 1)
        self.assertEqual(calls["page"], 1)
        asyncio.run(provider.fetch(StubClient(), "EGLL"))
        self.assertEqual(calls["page"], 1)
        self.assertEqual(asyncio.run(provider.fetch(StubClient(), "LFPG")), [])


class ChartFoxTest(unittest.TestCase):
    def test_pkce_challenge(self):
        verifier, challenge = pkce_pair()
        self.assertNotEqual(verifier, challenge)
        self.assertNotIn("=", verifier)
        self.assertNotIn("=", challenge)
        import hashlib
        import base64
        expected = base64.urlsafe_b64encode(
            hashlib.sha256(verifier.encode("ascii")).digest()
        ).rstrip(b"=").decode("ascii")
        self.assertEqual(challenge, expected)

    def test_provider_maps_types(self):
        provider = ChartFoxProvider({"enabled": True})
        self.assertEqual(provider._to_chart("SBGR", {"id": 7, "name": "ILS 28R", "type": 6}).type, "IAC")
        self.assertEqual(provider._to_chart("SBGR", {"id": 8, "name": "SID A", "type": 4}).type, "SID")
        self.assertEqual(provider._to_chart("SBGR", {"id": 9, "name": "STAR B", "type": 5}).type, "STAR")
        self.assertEqual(provider._to_chart("SBGR", {"id": 10, "name": "Ground", "type": 3}).type, "ADC")
        self.assertEqual(provider._to_chart("SBGR", {"id": 11, "name": "Briefing", "type": 99}).type, "OTHER")
        chart = provider._to_chart("SBGR", {"id": 12, "name": "Gen", "type": None})
        self.assertEqual(chart.url, "/api/chartfox/chart/12")
        self.assertEqual(chart.source, "chartfox")
        self.assertIsNone(provider._to_chart("SBGR", {"name": "sem id"}))

    def test_not_available_without_token(self):
        provider = ChartFoxProvider({"enabled": True, "client_id": "abc"})
        self.assertFalse(provider.available())

    def test_login_requires_client_id(self):
        auth = ChartFoxAuth({"token_path": "cache/_test_cf.json"})
        with self.assertRaises(RuntimeError):
            auth.start_login()
        auth.client_id = "cid"
        url = auth.start_login()
        self.assertIn("/oauth/authorize?", url)
        self.assertIn("code_challenge_method=S256", url)
        self.assertIn("client_id=cid", url)


class DkNaviairTest(unittest.TestCase):
    TREE = {
        0: [
            {"id": 295, "title": "01. AIP Danmark", "isDir": True, "hasChildren": True},
        ],
        295: [
            {"id": 296, "title": "AIP PART 3 - FLYVEPLADSER (AD)", "isDir": True},
        ],
        296: [
            {"id": 304, "title": "AD 2 AERODROMES", "isDir": True},
        ],
        304: [
            {"id": 378, "title": "K\u00f8benhavn Kastrup - EKCH", "isDir": True},
        ],
        378: [
            {"id": 390, "title": "01. EKCH Text", "isDir": False,
             "href": "/media/files/a/EK_AD_2_EKCH_en.pdf"},
            {"id": 392, "title": "02. EKCH ADC", "isDir": False,
             "href": "/media/files/b/EK_AD_2_EKCH_ADC_en.pdf"},
            {"id": 403, "title": "03. EKCH APDC", "isDir": False,
             "href": "/media/files/c/EK_AD_2_EKCH_APDC_en.pdf"},
            {"id": 424, "title": "06. EKCH GMC - 1", "isDir": False,
             "href": "/media/files/d/EK_AD_2_EKCH_GMC_1_en.pdf"},
            {"id": 1349, "title": "14. EKCH AOC - A RWY 04L", "isDir": False,
             "href": "/media/files/e/EK_AD_2_EKCH_AOC_A_04_L_en.pdf"},
            {"id": 2456, "title": "22. EKCH RNAV SID RWY 04 L - 1", "isDir": False,
             "href": "/media/files/f/EK_AD_2_EKCH_RNAV_SID_04_L_1_en.pdf"},
            {"id": 2500, "title": "50. EKCH ILS RWY 22R", "isDir": False,
             "href": "/media/files/g/EK_AD_2_EKCH_ILS_22_R_en.pdf"},
        ],
    }

    def _provider(self):
        provider = DkNaviairProvider({})

        async def children(client, parent_id):
            return DkNaviairTest.TREE.get(parent_id, [])

        provider._children = children
        return provider

    def test_supports(self):
        provider = DkNaviairProvider({})
        self.assertTrue(provider.supports("EKCH"))
        self.assertTrue(provider.supports("BGGH"))
        self.assertFalse(provider.supports("LROP"))

    def test_fetch_classifies_and_strips_numbering(self):
        provider = self._provider()
        charts = asyncio.run(provider.fetch(None, "EKCH"))
        types = {c.type for c in charts}
        self.assertEqual(types, {"ADC", "PDC", "AGMC", "AOC", "SID", "IAC"})
        self.assertEqual(len(charts), 6)
        self.assertEqual({c.source for c in charts}, {"dk_naviair"})
        aoc = next(c for c in charts if c.type == "AOC")
        self.assertEqual(aoc.runway, "04L")
        self.assertEqual(aoc.name, "EKCH AOC - A RWY 04L")
        self.assertTrue(aoc.url.startswith("https://aim.naviair.dk/media/"))
        self.assertFalse(any("Text" in c.name for c in charts))

    def test_fetch_unknown_icao_returns_empty(self):
        provider = self._provider()
        self.assertEqual(asyncio.run(provider.fetch(None, "EXXX")), [])


if __name__ == "__main__":
    unittest.main()
