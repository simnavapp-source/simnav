"""Chart providers."""

from .af_acaa import AfAcaaProvider
from .aisweb import AISWebProvider
from .aim_sg import AimSgProvider
from .aim_th import AimThProvider
from .al_albcontrol import AlAlbcontrolProvider
from .am_armats import AmArmatsProvider
from .anac_ar import AnacArProvider
from .asecna_aim import AsecnaAimProvider
from .au_airservices import AuAirservicesProvider
from .ba_bhansa import BaBhansaProvider
from .bd_caab import BdCaabProvider
from .bh_caa import BhCaaProvider
from .bm_baa import BmBaaProvider
from .bn_dca import BnDcaProvider
from .bs_bansa import BsBansaProvider
from .bt_doat import BtDoatProvider
from .by_ban import ByBanProvider
from .ca_cac import CaCacProvider
from .chartfox import ChartFoxProvider
from .chile_dgac import ChileDgacProvider
from .co_aerocivil import CoAerocivilProvider
from .cocesna import CocesnaProvider
from .cu_iacc import CuIaccProvider
from .custom import CustomProvider
from .cv_asa import CvAsaProvider
from .cz_rlp import CzRlpProvider
from .de_dfs import DeDfsProvider
from .dk_naviair import DkNaviairProvider
from .do_idac import DoIdacProvider
from .dz_sia import DzSiaProvider
from .eb_skeyes import EbSkeyesProvider
from .ec_dgac_ifis3 import EcDgacIfis3Provider
from .ee_eans import EeEansProvider
from .ef_ais import EfAisProvider
from .ei_airnav import EiAirnavProvider
from .en_avinor import EnAvinorProvider
from .ep_pansa import EpPansaProvider
from .es_enaire import EsEnaireProvider
from .es_lfv import EsLfvProvider
from .eu_table import classify_eu_table, parse_table
from .fa_caa import FaCaaProvider
from .fk_cad import FkCadProvider
from .faa import FAAProvider
from .fr_sia import FrSiaProvider
from .ge_airnav import GeAirnavProvider
from .hk_cad import HkCadProvider
from .hu_hc import HuHcProvider
from .in_aai import InAaiProvider
from .is_avians import IsAviansProvider
from .mk_mnav import MkMnavProvider
from .kr_koca import KrKocaProvider
from .kw_dgca import KwDgcaProvider
from .ky_ciaa import KyCiaaProvider
from .kg_ansp import KgAnspProvider
from .kz_ans import KzAnsProvider
from .lk_aims import LkAimsProvider
from .lo_austrocontrol import LoAustrocontrolProvider
from .ly_caa import LyCaaProvider
from .lp_nav import LpNavProvider
from .na_ncaa import NaNcaaProvider
from .np_caan import NpCaanProvider
from .nz_aip import NzAipProvider
from .om_caa import OmCaaProvider
from .opennav import OpenNavProvider
from .pa_aac import PaAacProvider
from .py_dinac import PyDinacProvider
from .rs_smatsa import RsSmatsaProvider
from .rw_rac import RwRacProvider
from .sa_sans import SaSansProvider
from .si_aim import SiAimProvider
from .mm_dca import MmDcaProvider
from .mn_ais import MnAisProvider
from .mv_mnats import MvMnatsProvider
from .my_caam import MyCaamProvider
from .mo_aacm import MoAacmProvider
from .mu_caa import MuCaaProvider
from .qa_caa import QaCaaProvider
from .ro_romatsa import RoRomatsaProvider
from .lv_lgs import LvLgsProvider
from .sk_lps import SkLpsProvider
from .sh_atns import ShAtnsProvider
from .ss_scaa import SsScaaProvider
from .sy_gaca import SyGacaProvider
from .tt_caa import TtCaaProvider
from .tn_dcansp import TnDcanspProvider
from .tl_aactl import TlAactlProvider
from .tm_caica import TmCaicaProvider
from .tw_caa import TwCaaProvider
from .uk_nats import UkNatsProvider
from .uy_dinacia import UyDinaciaProvider
from .vn_vatm import VnVatmProvider
from .vu_aip import VuAipProvider
from .xk_kans import XkKansProvider

__all__ = [
    "AfAcaaProvider",
    "AISWebProvider",
    "AimSgProvider",
    "AimThProvider",
    "AlAlbcontrolProvider",
    "AmArmatsProvider",
    "AnacArProvider",
    "AsecnaAimProvider",
    "AuAirservicesProvider",
    "BaBhansaProvider",
    "BdCaabProvider",
    "BhCaaProvider",
    "BmBaaProvider",
    "BnDcaProvider",
    "BsBansaProvider",
    "BtDoatProvider",
    "ChartFoxProvider",
    "ChileDgacProvider",
    "CoAerocivilProvider",
    "CocesnaProvider",
    "CuIaccProvider",
    "CustomProvider",
    "CvAsaProvider",
    "CzRlpProvider",
    "DeDfsProvider",
    "DkNaviairProvider",
    "DoIdacProvider",
    "DzSiaProvider",
    "EbSkeyesProvider",
    "EcDgacIfis3Provider",
    "EeEansProvider",
    "EfAisProvider",
    "EiAirnavProvider",
    "EnAvinorProvider",
    "EpPansaProvider",
    "EsEnaireProvider",
    "EsLfvProvider",
    "FaCaaProvider",
    "FAAProvider",
    "FkCadProvider",
    "FrSiaProvider",
    "GeAirnavProvider",
    "HkCadProvider",
    "HuHcProvider",
    "InAaiProvider",
    "IsAviansProvider",
    "KrKocaProvider",
    "KwDgcaProvider",
    "KyCiaaProvider",
    "KgAnspProvider",
    "KzAnsProvider",
    "LkAimsProvider",
    "LoAustrocontrolProvider",
    "LyCaaProvider",
    "LpNavProvider",
    "NaNcaaProvider",
    "NpCaanProvider",
    "NzAipProvider",
    "OmCaaProvider",
    "OpenNavProvider",
    "PaAacProvider",
    "PyDinacProvider",
    "RsSmatsaProvider",
    "RwRacProvider",
    "SaSansProvider",
    "MmDcaProvider",
    "MnAisProvider",
    "MoAacmProvider",
    "MuCaaProvider",
    "MvMnatsProvider",
    "MyCaamProvider",
    "QaCaaProvider",
    "RoRomatsaProvider",
    "LvLgsProvider",
    "SkLpsProvider",
    "ShAtnsProvider",
    "SsScaaProvider",
    "SyGacaProvider",
    "TtCaaProvider",
    "TnDcanspProvider",
    "TlAactlProvider",
    "TmCaicaProvider",
    "TwCaaProvider",
    "UkNatsProvider",
    "UyDinaciaProvider",
    "VnVatmProvider",
    "VuAipProvider",
    "XkKansProvider",
]
