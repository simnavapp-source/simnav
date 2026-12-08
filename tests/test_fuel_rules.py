"""Wrapper pytest para as guardas textuais das regras de combustível IFR."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "simnav" / "static" / "app.js").read_text(encoding="utf-8")
HTML = (ROOT / "simnav" / "static" / "index.html").read_text(encoding="utf-8")
STYLE = (ROOT / "simnav" / "static" / "style.css").read_text(encoding="utf-8")


def test_ifr_rule_selector_and_sources():
    assert 'id="route-ifr-rule"' in HTML
    assert 'id="route-ifr-engine"' in HTML
    assert '<option value="anac">' in HTML
    assert '<option value="faa">' in HTML
    assert '<option value="easa">' in HTML
    assert "RBAC91EMD08.pdf" in APP
    assert "section-91.167" in APP
    assert "CAT.OP.MPA.181(c)" in APP


def test_abc_and_pilot_priority():
    assert "plan.fuelAbc = {" in APP
    assert "pilotOfpKeysByPlan" in APP
    assert "syncPlanOfpDerived(plan);" in APP
    assert ">Reserva final</label>" in HTML
    assert "A = táxi + trip" in HTML
    assert "function vfrReserveMinutesFor(" in APP
    assert 'return dayNight === "diurno" ? 30 : 45;' in APP
    assert "VFR: reserva final mínima de" in APP


def test_capacity_deficit_warns_without_blocking():
    assert "function fuelCapacityStatus(" in APP
    assert "function fuelCapacityWarningText(" in APP
    assert "function fuelCapacityWarningChip(" in APP
    assert "NÃO é aprovável" in APP
    assert "o piloto assume a responsabilidade" in APP
    assert "Plano gerado, mas não aprovável" in APP
    assert "missing += fuelCapacityWarningChip(plan)" in APP
    assert "plan.fuelCalculated = Number(plan.fuel_ramp_kg) > 0;" in APP
    assert "function unmarkPilotOfpField(" in APP
    assert "function resetPlanFuelToAuto(" in APP
    assert '"route-ifr-rule-hint", "ofp-fuel-rule-hint"' in APP
    assert ".plan-fuel-deficit-chip" in STYLE
    assert ".fuel-capacity-alert" in STYLE


def test_rv10_flow_uses_published_range_and_level_keeps_waypoints():
    assert "rangeMi: 825" in APP
    assert "rangeNm: 717" in APP
    assert "function vansDerivedFuelFlowKgH(" in APP
    assert "75% a 8.000 ft" in APP
    assert "vans_fuel_flow_correction" in APP
    assert '"route-ifr-rule", "route-ifr-engine", "route-level"' in APP
    assert "Nível não muda a geometria" in APP
    assert "initial_altitude: altitudeFt" in APP
    assert "row.altitude_feet = altitudeFt" in APP
    assert "!parsedMid.length && currentMid.length" in APP
    assert "(routeUnchanged || !routeText)" in APP
    assert "Waypoints preservados" in APP
    assert "function refreshMigratedPlanFuel(" in APP
    assert "cfgState.profileFuelMigrated" in APP
    assert "refreshMigratedPlanFuel();" in APP


def test_day_night_is_information_only():
    assert "function ifrDayNightInfo(" in APP
    assert "sem efeito na reserva IFR" in APP
    assert "§91.167 (IFR) não distingue dia/noite" in APP
    assert "plan.etd já é instante UTC" in APP
    assert "origin_tz_offset * 3600000" not in APP.split("function ifrDayNightInfo(")[1].split("function renderIfrRuleHint(")[0]


def test_ferry_payload_is_local():
    assert 'id="ferry-pax"' in HTML
    assert 'id="ferry-cargo"' in HTML
    assert "function ferryPayloadForPlan(" in APP
    assert "clearAutoOfpFieldsForFerry()" in APP
