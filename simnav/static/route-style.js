/* SimNav — módulo único de estilo de rota.
 *
 * Toda a interface (plano manual, plano SimBrief, mapa principal, Monitor e
 * espelho) usa esta paleta. O algoritmo de desenho vive em app.js, em
 * drawRoute(), que consome RouteStyle.palette em todos os contextos.
 */
(function (global) {
  "use strict";

  const palette = {
    // Halo fino: a magenta domina a linha, sem o aspecto "grosso vermelho-escuro".
    casing: { color: "#a02c30", weight: 6, opacity: 0.35 },
    line: { color: "#e8575a", weight: 4, opacity: 0.95 },
    fix: { color: "#d100b8", strokeWidth: 2, tipClass: "fix-label-tip" },
    procedure: {
      halo: { color: "#ffffff", weight: 7, opacity: 0.85 },
      core: { color: "#d100b8", weight: 3, opacity: 0.95 },
      dashArray: "5 6",
    },
    alternate: { color: "#7b8794", weight: 2, opacity: 0.85, dashArray: "4 5", marker: "#f59e0b" },
    endpoint: { origin: "#22c55e", destination: "#ef4444", radius: 9, stroke: "#ffffff", strokeWidth: 2 },
    tocTod: { color: "#facc15", radius: 6, fillOpacity: 0.28 },
    pane: { name: "simnavRoutePane", zIndex: 450 },
    labels: { airport: "airport-label" },
  };

  function lineOptions(kind, pane, extra) {
    const style = palette[kind] || palette.line;
    return Object.assign({
      pane: pane || palette.pane.name,
      color: style.color,
      weight: style.weight,
      opacity: style.opacity,
      lineCap: "round",
      lineJoin: "round",
    }, style.dashArray ? { dashArray: style.dashArray } : {}, extra || {});
  }

  function ensurePane(map) {
    if (!map || map.getPane(palette.pane.name)) return palette.pane.name;
    const pane = map.createPane(palette.pane.name);
    pane.style.zIndex = String(palette.pane.zIndex);
    pane.style.pointerEvents = "none";
    return palette.pane.name;
  }

  // Pontos(com flags de procedimento/aerovia) usados por todas as telas.
  function pointsFromPlan(plan, detailed) {
    if (!plan) return [];
    const origin = isFiniteCoord(plan.origin_lat, plan.origin_lon)
      ? { ident: plan.dep || "", lat: Number(plan.origin_lat), lon: Number(plan.origin_lon), via: "DCT" }
      : null;
    const dest = isFiniteCoord(plan.destination_lat, plan.destination_lon)
      ? { ident: plan.arr || "", lat: Number(plan.destination_lat), lon: Number(plan.destination_lon), via: "DCT" }
      : null;
    if (!origin || !dest) return [];
    const mids = detailed
      ? (typeof routePointsFromPlan === "function"
        ? routePointsFromPlan(plan).slice(1, -1)
        : [])
      : [];
    if (!mids.length && Array.isArray(plan.waypoints)) {
      mids.push(...plan.waypoints.filter((w) => w && isFiniteCoord(w.lat, w.lon)).map((w) => ({
        ident: w.ident || "", lat: Number(w.lat), lon: Number(w.lon), via: w.via || "DCT",
        procDashed: !!w.procDashed, procApprox: !!w.procApprox, frequency: w.frequency || "",
      })));
    }
    return [origin, ...mids, dest];
  }

  function mapLibreLayers(ids) {
    const i = ids || {};
    const layout = { "line-join": "round", "line-cap": "round" };
    return [
      {
        id: i.casing || "simnav-route-casing", type: "line", source: "simnav-route",
        layout,
        paint: {
          "line-color": palette.casing.color,
          "line-width": palette.casing.weight,
          "line-opacity": palette.casing.opacity,
        },
      },
      {
        id: i.line || "simnav-route-line", type: "line", source: "simnav-route",
        layout,
        paint: {
          "line-color": palette.line.color,
          "line-width": palette.line.weight,
          "line-opacity": palette.line.opacity,
        },
      },
    ];
  }

  global.RouteStyle = {
    palette,
    lineOptions,
    ensurePane,
    pointsFromPlan,
    mapLibreLayers,
    fitOptions: { plan: { padding: [30, 30], maxZoom: 12 }, monitor: { padding: [20, 20], maxZoom: 12 } },
  };
})(window);
