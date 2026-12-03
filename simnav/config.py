import glob
import json
import os
from copy import deepcopy
from pathlib import Path

DEFAULT_CONFIG = {
    "server": {"host": "0.0.0.0", "port": 8000},
    "telemetry": {"source": "auto", "mock": False, "debug": False},
    "xplane": {
        "enabled": True,
        "host": "127.0.0.1",
        "port": 49000,
        "web_port": 8086,
        "web_ports": [],
        "web_rest_hz": 5,
        "frequency_hz": 10,
    },
    "msfs": {"enabled": True, "poll_hz": 10},
    "navdata": {
        "xplane_root": None,
        "custom_data_path": None,
        "apt_dat_path": None,
        # auto: base do simulador/servidor (LAN) e, sem ela, a base importada.
        # imported: força a base local (modo offline/teste).
        "source": "auto",
        "import_dir": "navdata/imported",
    },
    "terrain": {
        "enabled": True,
        "corridor_nm": 10,
        "clearance_ft": 1000,
        "high_clearance_ft": 2000,
        "high_threshold_ft": 5000,
        "cache_dir": "cache/terrain",
        "timeout_s": 12,
    },
    "aircraft": {
        "name": "Generic jet",
        "cruise_tas_kt": 250.0,
        "cruise_fuel_flow_kg_h": 800.0,
        "climb_fuel_kg": 200.0,
        "taxi_fuel_kg": 30.0,
        "reserve_minutes": 45,
        "contingency_pct": 5.0,
    },
    "charts": {
        "timeout_s": 15,
        "aisweb": {
            "enabled": True,
            "base": "https://aisweb.decea.mil.br",
            "restrict_to": ["S"],
        },
        "opennav": {
            "enabled": True,
            "base": "https://opennav.com",
            "restrict_to": ["UU", "UL", "US", "UN", "UH", "UI", "UR", "UW", "UO", "UE"],
            "cache_seconds": 21600,
        },
        "chartfox": {
            "enabled": False,
            "base": "https://api.chartfox.org",
            "client_id": "",
            "token": "",
            "scopes": "charts:index charts:view charts:geos charts:files airports:view",
            "redirect_uri": "http://127.0.0.1:8000/chartfox/callback",
            "token_path": "cache/chartfox_token.json",
        },
        "faa": {
            "enabled": True,
            "base": "https://aeronav.faa.gov",
            "restrict_to": ["K", "PA", "PH", "PG", "PT", "PK", "PM", "PW", "TJ", "TI", "NS"],
            "refresh_days": 20,
        },
        "anac_ar": {
            "enabled": True,
            "base": "https://ais.anac.gob.ar",
            "cache_seconds": 21600,
        },
        "py_dinac": {
            "enabled": True,
            "index_url": "https://rapy.dinac.gov.py/v3/index.php/ais/aip-paraguay",
            "restrict_to": ["SG"],
            "cache_seconds": 21600,
            "refresh_days": 7,
        },
        "ec_dgac_ifis3": {
            "enabled": True,
            "index_url": "https://www.ais.aviacioncivil.gob.ec/ifis3/aip/",
            "download_url": "https://www.ais.aviacioncivil.gob.ec/ifis3/aip/download/s/",
            "restrict_to": ["SE"],
            "cache_seconds": 21600,
        },
        "uy_dinacia": {
            "enabled": True,
            "index_url": "https://www.dinacia.gub.uy/ais/aip-uruguay",
            "restrict_to": ["SU"],
            "cache_seconds": 21600,
            "refresh_days": 7,
        },
        "aim_sg": {
            "enabled": True,
            "index_url": "https://aim-sg.caas.gov.sg/aip/",
            "cache_seconds": 3600,
        },
        "aim_th": {
            "enabled": True,
            "index_url": "https://aip.caat.or.th/",
            "cache_seconds": 3600,
        },
        "chile_dgac": {
            "enabled": True,
            "index_pages": [
                "https://aipchile.dgac.gob.cl/aip/vol2/seccion/proc",
                "https://aipchile.dgac.gob.cl/aip/vol2/seccion/proc/pagina/01",
            ],
            "cache_seconds": 21600,
        },
        "ca_cac": {
            "enabled": True,
            "index_url": "https://www.navcanada.ca/en/aeronautical-information/operational-guides.aspx",
            "restrict_to": ["CY"],
            "cache_seconds": 21600,
            "bundle_seconds": 3600,
        },
        "co_aerocivil": {
            "enabled": True,
            "index_url": "https://eaip-colombia.atnaerocivil.gov.co/eaip/",
            "cache_seconds": 3600,
        },
        "cocesna": {
            "enabled": True,
            "restrict_to": ["MZ", "MS", "MH", "MG", "MN", "MR"],
            "cache_seconds": 21600,
        },
        "pa_aac": {
            "enabled": True,
            "index_url": "https://www.aeronautica.gob.pa/ais-aip/",
            "restrict_to": ["MP"],
            "cache_seconds": 21600,
            "bundle_seconds": 3600,
        },
        "es_enaire": {
            "enabled": True,
            "index_url": "https://aip.enaire.es/AIP/AIP-en.html",
            "restrict_to": ["LE", "GC"],
            "cache_seconds": 21600,
        },
        "uk_nats": {
            "enabled": True,
            "listing_url": (
                "https://nats-uk.ead-it.com/cms-nats/opencms/en/Publications/AIP/"
            ),
            "restrict_to": ["EG"],
            "cache_seconds": 21600,
        },
        "au_airservices": {
            "enabled": True,
            "landing_url": "https://www.airservicesaustralia.com/aip/aip.asp?pg=10",
            "ersa_url": "https://www.airservicesaustralia.com/aip/aip.asp",
            "restrict_to": ["Y"],
            "cache_seconds": 21600,
        },
        "in_aai": {
            "enabled": True,
            "home_url": "https://aim-india.aai.aero/",
            "base_url": "https://aim-india.aai.aero/eaip/",
            "restrict_to": ["V"],
            "cache_seconds": 21600,
        },
        "fr_sia": {
            "enabled": True,
            "sitemap_url": "https://www.sia.aviation-civile.gouv.fr/plandesite",
            "media_root": "https://www.sia.aviation-civile.gouv.fr/media",
            "packages": {
                "LF": "FRANCE",
                "NT": "PAC-P",
                "NW": "PAC-N",
                "NL": "PAC-N",
                "SO": "CAR-SAM-NAM",
                "TF": "CAR-SAM-NAM",
                "FM": "RUN",
            },
            "restrict_to": ["LF", "NT", "NW", "NL", "SO", "TF", "FM"],
            "cache_seconds": 21600,
        },
        "nz_aip": {
            "enabled": True,
            "index_url": "https://www.aip.net.nz/",
            "category_url": "https://www.aip.net.nz/document-category/Aerodrome-Charts/",
            "restrict_to": ["NZ"],
            "cache_seconds": 21600,
        },
        "vu_aip": {
            "enabled": True,
            "pdf_url": "https://vli.vu/wp-content/uploads/2022/11/c48a7-aip_vanuatu_bkmk_17jun21.pdf",
            "restrict_to": ["NV"],
            "cache_seconds": 21600,
        },
        "om_caa": {
            "enabled": True,
            "index_url": "https://aim.caa.gov.om/eAIP_Oman/",
            "restrict_to": ["OO"],
            "cache_seconds": 21600,
        },
        "bh_caa": {
            "enabled": True,
            "index_url": "https://aim.mtt.gov.bh/eaip",
            "restrict_to": ["OB"],
            "cache_seconds": 21600,
        },
        "bm_baa": {
            "enabled": True,
            "index_url": "https://www.airportauthority.bm/eaip/history-en-GB.html",
            "restrict_to": ["TX"],
            "cache_seconds": 21600,
        },
        "fk_cad": {
            "enabled": True,
            "index_url": "https://www.gov.fk/civilaviation/aip/information/",
            "restrict_to": ["SFAL"],
            "cache_seconds": 21600,
        },
        "af_acaa": {
            "enabled": True,
            "index_url": "https://www.afgais.com/",
            "restrict_to": ["OA"],
            "cache_seconds": 21600,
        },
        "cu_iacc": {
            "enabled": True,
            "index_url": "https://aismet.avianet.cu/html/aip.html",
            "restrict_to": ["MU"],
            "cache_seconds": 21600,
            "bundle_seconds": 3600,
        },
        "ly_caa": {
            "enabled": True,
            "index_url": "https://caa.gov.ly/ais/AeronauticalInformationService",
            "restrict_to": ["HL"],
            "cache_seconds": 21600,
            "bundle_seconds": 3600,
        },
        "vn_vatm": {
            "enabled": True,
            "index_url": (
                "https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/"
                "AIPVietNam/AIP/history-en-GB.html"
            ),
            "restrict_to": ["VV"],
            "cache_seconds": 21600,
        },
        "mm_dca": {
            "enabled": True,
            "index_url": "https://www.ais.gov.mm/eAIP/history-en-GB.html",
            "restrict_to": ["VY"],
            "cache_seconds": 21600,
        },
        "bs_bansa": {
            "enabled": True,
            "index_url": "https://bansabahamas.com/aip.html",
            "menu_url": "https://bansabahamas.com/fileaipbansa.json?format=json",
            "restrict_to": ["MY"],
            # Signed S3 chart links expire after 10 minutes; refresh sooner.
            "cache_seconds": 240,
        },
        "tl_aactl": {
            "enabled": True,
            "index_url": "https://aactl.gov.tl/aip/aip-list",
            "api_url": "https://aactl.gov.tl/api/documents?status=ALL&limit=200",
            "restrict_to": ["WP"],
            "cache_seconds": 21600,
            "bundle_seconds": 21600,
        },
        "sh_atns": {
            "enabled": True,
            "index_url": "https://atns.com/products/aim/St%20Helena%20Airport",
            "restrict_to": ["FH"],
            "cache_seconds": 21600,
        },
        "ss_scaa": {
            "enabled": True,
            "index_url": "https://sscaa.gov.ss/publications/aip/",
            "restrict_to": ["HS"],
            "cache_seconds": 21600,
            "bundle_seconds": 3600,
        },
        "sy_gaca": {
            "enabled": True,
            "index_url": "https://eaip.gaca.gov.sy/eaip",
            "restrict_to": ["OS"],
            "cache_seconds": 21600,
        },
        "mo_aacm": {
            "enabled": True,
            "index_url": "https://www.aacm.gov.mo/en/industry-page/DataCompilation/AIP",
            "restrict_to": ["VM"],
            "cache_seconds": 21600,
            "bundle_seconds": 3600,
        },
        "mu_caa": {
            "enabled": True,
            "index_url": "https://civil-aviation.govmu.org/eAIP/eAIPMauritius/index.html",
            "restrict_to": ["FI"],
            "cache_seconds": 21600,
        },
        "qa_caa": {
            "enabled": True,
            "index_url": "https://aim.gov.qa/AIP/QA-history-en-GB.html",
            "restrict_to": ["OT"],
            "cache_seconds": 21600,
        },
        "sa_sans": {
            "enabled": True,
            "history_url": (
                "https://aimss.sans.com.sa/assets/FileManagerFiles/"
                "History-en-SA.html"
            ),
            "restrict_to": ["OE"],
            "cache_seconds": 21600,
        },
        "kg_ansp": {
            "enabled": True,
            "index_url": "https://ais.ansp.kg/",
            "restrict_to": ["UC"],
            "cache_seconds": 21600,
        },
        "tm_caica": {
            "enabled": True,
            "menu_url": "http://www.caica.ru/aiptkm/validaip/html/menueng.htm",
            "restrict_to": ["UT"],
            "cache_seconds": 21600,
        },
        "tn_dcansp": {
            "enabled": True,
            "index_url": "https://aim.dc-ansp.org/eAIP/default.html",
            "restrict_to": ["TN"],
            "cache_seconds": 21600,
        },
        "ky_ciaa": {
            "enabled": True,
            "index_url": "https://www.caymanairports.com/aeronautical-information-publication",
            "restrict_to": ["MW"],
            "cache_seconds": 21600,
            "bundle_seconds": 3600,
        },
        "lo_austrocontrol": {
            "enabled": True,
            "root_url": "https://eaip.austrocontrol.at/",
            "restrict_to": ["LO"],
            "cache_seconds": 21600,
        },
        "ep_pansa": {
            "enabled": True,
            "publications_url": "https://ais.pansa.pl/en/publications/aip-poland/",
            "restrict_to": ["EP"],
            "cache_seconds": 21600,
        },
        "fa_caa": {
            "enabled": True,
            "index_pages": [
                "https://www.caa.co.za/industry-information/aeronautical-information-aeronautical-charts/",
                "https://www.caa.co.za/aip/",
                "https://www.caa.co.za/industry-information/aip-amendments/",
            ],
            "restrict_to": ["FA"],
            "cache_seconds": 21600,
        },
        "lp_nav": {
            "enabled": True,
            "html_root": (
                "https://ais.nav.pt/wp-content/uploads/AIS_Files/eAIP_Current/"
                "eAIP_Online/eAIP/html/"
            ),
            "restrict_to": ["LP"],
            "cache_seconds": 21600,
        },
        "eb_skeyes": {
            "enabled": True,
            "html_root": (
                "https://ops.skeyes.be/html/belgocontrol_static/eaip/"
                "eAIP_Main/html/"
            ),
            "restrict_to": ["EB", "EL"],
            "cache_seconds": 21600,
        },
        "en_avinor": {
            "enabled": True,
            "index_url": (
                "https://aim-prod.avinor.no/no/AIP/View/Index/156/"
                "history-no-NO.html"
            ),
            "restrict_to": ["EN"],
            "cache_seconds": 21600,
        },
        "ef_ais": {
            "enabled": True,
            "history_url": "https://www.ais.fi/eaip/",
            "restrict_to": ["EF"],
            "cache_seconds": 21600,
        },
        "es_lfv": {
            "enabled": True,
            "offline_url": "https://aro.lfv.se/content/eaip/default_offline.html",
            "restrict_to": ["ES"],
            "cache_seconds": 21600,
        },
        "ee_eans": {
            "enabled": True,
            "index_url": "https://aim.eans.ee/eaip/",
            "restrict_to": ["EE"],
            "cache_seconds": 21600,
        },
        "ei_airnav": {
            "enabled": True,
            "history_url": (
                "https://www.airnav.ie/air-traffic-management/"
                "aeronautical-information-management"
            ),
            "restrict_to": ["EI"],
            "cache_seconds": 21600,
        },
        "cz_rlp": {
            "enabled": True,
            "html_root": "https://aim.rlp.cz/eaip/html/",
            "restrict_to": ["LK"],
            "cache_seconds": 21600,
        },
        "dk_naviair": {
            "enabled": True,
            "api_url": "https://aim.naviair.dk/umbraco/api/naviairapi/getnodesforparent",
            "restrict_to": ["EK", "BG"],
            "cache_seconds": 21600,
        },
        "by_ban": {
            "enabled": True,
            "history_url": "https://www.ban.by/en/aeronautical-information-aip/amdt",
            "restrict_to": ["UM"],
            "cache_seconds": 21600,
        },
        "do_idac": {
            "enabled": True,
            "index_url": "https://aip.sna.gob.do/Aip/Aerodromes",
            "restrict_to": ["MD"],
            "cache_seconds": 21600,
        },
        "dz_sia": {
            "enabled": True,
            "index_url": "https://sia-enna.dz/aeronautical-information-publication.html",
            "restrict_to": ["DA"],
            "cache_seconds": 21600,
        },
        "asecna_aim": {
            "enabled": True,
            "menu_url": "https://aim.asecna.aero/html/eAIP/FR-menu-fr-FR.html",
            "restrict_to": [
                "DB", "DF", "DI", "DR", "DX", "FC", "FE", "FG",
                "FK", "FM", "FO", "FT", "GA", "GG", "GO", "GQ",
            ],
            "cache_seconds": 21600,
        },
        "sk_lps": {
            "enabled": True,
            "index_url": "https://aim.lps.sk/web/index.php?fn=200&lng=en",
            "restrict_to": ["LZ"],
            "cache_seconds": 21600,
        },
        "si_aim": {
            "enabled": True,
            "root_url": (
                "https://aim.sloveniacontrol.si/aim/eAIP/Operations/"
                "2026-11-04/html/eAIP/"
            ),
            "restrict_to": ["LJ"],
            "cache_seconds": 21600,
        },
        "mk_mnav": {
            "enabled": True,
            "tree_url": "https://ais.m-nav.info/eAIP/current/en/tree_items.js",
            "restrict_to": ["LW"],
            "cache_seconds": 21600,
        },
        "lv_lgs": {
            "enabled": True,
            "index_url": "https://ais.lgs.lv/aiseaip",
            "restrict_to": ["EV"],
            "cache_seconds": 21600,
        },
        "hu_hc": {
            "enabled": True,
            "index_url": "https://ais-en.hungarocontrol.hu/aip/",
            "restrict_to": ["LH"],
            "cache_seconds": 21600,
        },
        "kz_ans": {
            "enabled": True,
            "index_url": "https://www.ans.kz/en/ais/eaip",
            "restrict_to": ["UA"],
            "cache_seconds": 21600,
        },
        "ge_airnav": {
            "enabled": True,
            "history_url": "https://airnav.ge/eaip/history-en-GB.html",
            "restrict_to": ["UG"],
            "cache_seconds": 21600,
        },
        "ba_bhansa": {
            "enabled": True,
            "updates_url": "https://eaip.bhansa.gov.ba/updates.json",
            "restrict_to": ["LQ"],
            "cache_seconds": 21600,
        },
        "al_albcontrol": {
            "enabled": True,
            "index_url": "https://www.albcontrol.al/aip/",
            "restrict_to": ["LA"],
            "cache_seconds": 21600,
        },
        "kw_dgca": {
            "enabled": True,
            "index_url": "https://www.dgca.gov.kw/aip",
            "restrict_to": ["OK"],
            "cache_seconds": 21600,
        },
        "hk_cad": {
            "enabled": True,
            "index_url": "https://www.ais.gov.hk/ais.json",
            "restrict_to": ["VH"],
            "cache_seconds": 21600,
        },
        "xk_kans": {
            "enabled": True,
            "index_url": "https://www.kans-ks.org/eAIP/default.html",
            "restrict_to": ["BK"],
            "cache_seconds": 21600,
        },
        "am_armats": {
            "enabled": True,
            "index_url": "https://armats.am/category/eaip/",
            "restrict_to": ["UD"],
            "cache_seconds": 21600,
        },
        "is_avians": {
            "enabled": True,
            "index_url": "https://eaip.avians.is/",
            "restrict_to": ["BI"],
            "cache_seconds": 21600,
        },
        "kr_koca": {
            "enabled": True,
            "history_url": "https://aim.koca.go.kr/eaipPub/Package/history-en-GB.html",
            "restrict_to": ["RK"],
            "cache_seconds": 21600,
        },
        "rs_smatsa": {
            "enabled": True,
            "index_url": "https://www.smatsa.rs/upload/aip/published/start_page.html",
            "restrict_to": ["LY"],
            "cache_seconds": 21600,
        },
        "rw_rac": {
            "enabled": True,
            "index_url": "https://rac.co.rw/eAIP%20Rwanda/default.html",
            "restrict_to": ["HR"],
            "cache_seconds": 21600,
        },
        "mv_mnats": {
            "enabled": True,
            "index_url": "https://mnats.aero/ais/aip",
            "restrict_to": ["VR"],
            "cache_seconds": 21600,
            "bundle_seconds": 3600,
        },
        "tt_caa": {
            "enabled": True,
            "charts_url": "https://caa.gov.tt/notices-to-operators-notification-original/trinidad-tobago-charts/",
            "restrict_to": ["TT"],
            "cache_seconds": 21600,
        },
        "tw_caa": {
            "enabled": True,
            "index_url": "https://ais.caa.gov.tw/eaip/",
            "restrict_to": ["RC"],
            "cache_seconds": 21600,
        },
        "bn_dca": {
            "enabled": True,
            "urls": [
                "https://www.dca.gov.bn/eaip/",
                "https://www.dca.gov.bn/aip-page/",
            ],
            "restrict_to": ["WB"],
            "cache_seconds": 21600,
            "bundle_seconds": 3600,
        },
        "bt_doat": {
            "enabled": True,
            "index_url": "https://www.doat.gov.bt/aip/",
            "restrict_to": ["VQ"],
            "cache_seconds": 21600,
        },
        "mn_ais": {
            "enabled": True,
            "index_url": "https://ais.mn/files/aip/eAIP/valid/html/index-en-MN.html",
            "restrict_to": ["ZM"],
            "cache_seconds": 21600,
        },
        "ro_romatsa": {
            "enabled": True,
            "index_url": "https://www.aisro.ro/aip/2026-10-01/html/en/index.html",
            "toc_url": "https://www.aisro.ro/aip/2026-10-01/html/en/aip_toc_ad.html",
            "restrict_to": ["LR"],
            "cache_seconds": 21600,
        },
        "custom": {"templates": [], "by_icao": {}},
        "proxy": {
            "enabled": True,
            "allow": [
                "aisweb.decea.gov.br",
                "aisweb.decea.mil.br",
                "ais.anac.gob.ar",
                "aim-sg.caas.gov.sg",
                "aip.caat.or.th",
                "aipchile.dgac.gob.cl",
                "eaip-colombia.atnaerocivil.gov.co",
                "www.cocesna.org",
                "www.aeronautica.gob.pa",
                "www.navcanada.ca",
                "aip.dfs.de",
                "www.ban.by",
                "aim.sloveniacontrol.si",
                "ais.m-nav.info",
                "www.airnav.ie",
                "aip.enaire.es",
                "www.aurora.nats.co.uk",
                "nats-uk.ead-it.com",
                "www.airservicesaustralia.com",
                "aim-india.aai.aero",
                "aim-india.aai.aero.in",
                "www.sia.aviation-civile.gouv.fr",
                "www.aip.net.nz",
                "vli.vu",
                "eaip.austrocontrol.at",
                "docs.pansa.pl",
                "www.caa.co.za",
                "caasanwebsitestorage.blob.core.windows.net",
                "ais.nav.pt",
                "ops.skeyes.be",
                "aim-prod.avinor.no",
                "www.ais.fi",
                "aro.lfv.se",
                "eaip.eans.ee",
                "aim.eans.ee",
                "aim.rlp.cz",
                "aim.lps.sk",
                "ais.lgs.lv",
                "ais.hungarocontrol.hu",
                "ais-en.hungarocontrol.hu",
                "www.ans.kz",
                "airnav.ge",
                "eaip.bhansa.gov.ba",
                "www.albcontrol.al",
                "www.dgca.gov.kw",
                "dgcawebappstg.blob.core.windows.net",
                "www.ais.gov.hk",
                "www.kans-ks.org",
                "armats.am",
                "eaip.avians.is",
                "www.smatsa.rs",
                "ais.mn",
                "aim.naviair.dk",
                "www.aisro.ro",
                "sia-enna.dz",
                "aim.asecna.aero",
                "rac.co.rw",
                "ais.caa.gov.tw",
                "mnats.aero",
                "portal.mnats.aero",
                "dca.gov.bn",
                "aim.koca.go.kr",
                "caa.gov.tt",
                "aim.caa.gov.om",
                "aim.mtt.gov.bh",
                "www.aacm.gov.mo",
                "aim.gov.qa",
                "aimss.sans.com.sa",
                "ais.ansp.kg",
                "www.caica.ru",
                "aim.dc-ansp.org",
                "www.caymanairports.com",
                "www.airportauthority.bm",
                "atns.com",
                "www.gov.fk",
                "eaip.gaca.gov.sy",
                "civil-aviation.govmu.org",
                "eaip.asa.cv",
                "www.ncaa.com.na",
                "aip.sna.gob.do",
                "aismet.avianet.cu",
                "sscaa.gov.ss",
                "caa.gov.ly",
                "aim.vatm.vn",
                "www.ais.gov.mm",
                "new.caab.gov.bd",
                "aip.caam.gov.my",
                "e-aip.caanepal.gov.np",
                "www.aimibsrilanka.lk",
                "www.doat.gov.bt",
                "bansabahamas.com",
                "aactl.gov.tl",
                "www.afgais.com",
                "a8bf88f8-284e-415e-8c9e-28f7a64dab52.usrfiles.com",
                "api.chartfox.org",
                "aeronav.faa.gov",
                "chartfox.org",
            ],
            "headers": {
                "www.aip.net.nz": {
                    "Cookie": "aip-disclaimer-accepted=1",
                    "Sec-Fetch-Mode": "navigate",
                    "Sec-Fetch-Dest": "document",
                    "Referer": "https://www.aip.net.nz/",
                },
            },
        },
    },
    "airports": {
        "ourairports": {"enabled": True, "refresh_days": 30},
    },
    "runways": {
        "by_icao": {},
    },
    "perfis": [],
    "perfisCfg": {"preferirTocTod": True},
    "airac": {"auto": True},
    "weather": {"enabled": True, "cache_seconds": 300, "timeout_s": 12},
    "simbrief": {"enabled": True, "username": "", "userid": ""},
    "storage": {"db_path": "simnav.db"},
    # Caixa preta: pasta dos voos gravados e taxa de amostragem. A gravação em
    # si é opt-in pelo botão na tela; nada é coletado automaticamente.
    "recorder": {"dir": "recordings", "sample_hz": 1.0},
    "map": {
        "orientation": "north",
        "basemap": "osm",
        "aircraft_icon": "monomotor",
        "aircraft_color": "#35e0c0",
        "aircraft_colors": {},
        "aircraft_size": 48,
        "simulate_track": False,
        "simulate_track_speed_kt": 480,
        "head_up": False,
        "navaid_range_nm": None,
        "zoom_readout": True,
        "layers": {"airports": True, "navaids": True, "fixes": True, "airways": True},
    },
}


def _merge(base, override):
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _merge(base[key], value)
        else:
            base[key] = value
    return base


def _xplane_dirs():
    candidates = []
    env = os.environ.get("XPLANE_PATH")
    if env:
        candidates.append(Path(env))
    for drive in "CDEFGH":
        candidates.append(Path(f"{drive}:\\X-Plane 12"))
        candidates.append(Path(f"{drive}:\\X-Plane 11"))
        candidates.append(Path(f"{drive}:\\Steam\\steamapps\\common\\X-Plane 12"))
        candidates.append(Path(f"{drive}:\\Steam\\steamapps\\common\\X-Plane 11"))
        candidates.append(Path(f"{drive}:\\Program Files\\Steam\\steamapps\\common\\X-Plane 12"))
        candidates.append(Path(f"{drive}:\\Program Files (x86)\\Steam\\steamapps\\common\\X-Plane 12"))
        for library in ("SteamLibrary", "Games", "X-Plane"):
            candidates.append(Path(f"{drive}:\\{library}\\steamapps\\common\\X-Plane 12"))
    for pattern in (
        "[A-Z]:\\X-Plane*",
        "[A-Z]:\\*/X-Plane*",
        "[A-Z]:\\*\\*/X-Plane*",
        "[A-Z]:\\*\\*\\*/X-Plane*",
    ):
        for match in glob.glob(pattern):
            candidates.append(Path(match))
    seen = []
    for cand in candidates:
        if cand not in seen:
            seen.append(cand)
    return seen


def _is_xplane_root(path):
    if not path:
        return False
    try:
        root = Path(path)
        if not root.is_dir():
            return False
        return (root / "X-Plane.exe").exists() or (
            (root / "Custom Data").is_dir() and (root / "Resources").is_dir()
        )
    except OSError:
        return False


def detect_xplane_root():
    for cand in _xplane_dirs():
        if _is_xplane_root(cand):
            return str(cand)
    return None


def _apt_dat_candidates(root_path):
    return [
        root_path / "Resources" / "default scenery" / "default apt dat"
        / "Earth nav data" / "apt.dat",
        root_path / "Global Scenery" / "Global Airports"
        / "Earth nav data" / "apt.dat",
    ]


def resolve_paths(config):
    nav = config["navdata"]
    root = nav.get("xplane_root")
    if root and not _is_xplane_root(root):
        root = None
    if not root:
        root = detect_xplane_root()
    nav["xplane_root"] = root
    if root:
        root_path = Path(root)
        custom = nav.get("custom_data_path")
        if not custom or not Path(custom).is_dir():
            derived = root_path / "Custom Data"
            if derived.is_dir():
                nav["custom_data_path"] = str(derived)
        apt = nav.get("apt_dat_path")
        if not apt or not Path(apt).is_file():
            for candidate in _apt_dat_candidates(root_path):
                if candidate.is_file():
                    nav["apt_dat_path"] = str(candidate)
                    break
    return config


def _drop_legacy_scenarios(config):
    """Ignora preferências da biblioteca de cenários removida, sem erro."""
    config.pop("scenarios", None)
    for section in (config.get("map") or {},):
        layers = section.get("layers")
        if isinstance(layers, dict):
            layers.pop("scenery", None)
        plan = section.get("plan")
        if isinstance(plan, dict):
            plan_layers = plan.get("layers")
            if isinstance(plan_layers, dict):
                plan_layers.pop("scenery", None)
    return config


def load_config(path=None):
    path = path or os.environ.get("SIMNAV_CONFIG") or "config.json"
    config = deepcopy(DEFAULT_CONFIG)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as handle:
            _merge(config, json.load(handle))
    _drop_legacy_scenarios(config)
    resolve_paths(config)
    return config


def save_config(config, path="config.json"):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(_drop_legacy_scenarios(config), handle, indent=2, ensure_ascii=False)
