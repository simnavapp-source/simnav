from . import geo


def build_route(points, perf=None):
    perf = perf or {}
    cruise_tas = float(perf.get("cruise_tas_kt", 250.0) or 250.0)
    cruise_flow = float(perf.get("cruise_fuel_flow_kg_h", 800.0) or 800.0)

    legs = []
    total_nm = 0.0
    for start, end in zip(points, points[1:]):
        distance = geo.haversine_nm(start["lat"], start["lon"], end["lat"], end["lon"])
        bearing = geo.initial_bearing_deg(start["lat"], start["lon"], end["lat"], end["lon"])
        total_nm += distance
        legs.append(
            {
                "from": start.get("ident"),
                "to": end.get("ident"),
                "from_lat": start["lat"],
                "from_lon": start["lon"],
                "to_lat": end["lat"],
                "to_lon": end["lon"],
                "distance_nm": distance,
                "bearing_deg": bearing,
                "bearing_label": geo.compass_label(bearing),
            }
        )

    ete_min = (total_nm / cruise_tas * 60.0) if cruise_tas > 0 else 0.0
    cruise_fuel = (total_nm / cruise_tas) * cruise_flow if cruise_tas > 0 else 0.0

    for leg in legs:
        leg_ete = (leg["distance_nm"] / cruise_tas * 60.0) if cruise_tas > 0 else 0.0
        leg["ete_min"] = leg_ete
        leg["fuel_kg"] = (leg["distance_nm"] / cruise_tas) * cruise_flow if cruise_tas > 0 else 0.0

    taxi = float(perf.get("taxi_fuel_kg", 30.0) or 0.0)
    climb = float(perf.get("climb_fuel_kg", 200.0) or 0.0)
    contingency_pct = float(perf.get("contingency_pct", 5.0) or 0.0)
    reserve_minutes = float(perf.get("reserve_minutes", 45.0) or 0.0)

    contingency = (taxi + climb + cruise_fuel) * contingency_pct / 100.0
    reserve = cruise_flow * reserve_minutes / 60.0
    total_fuel = taxi + climb + cruise_fuel + contingency + reserve

    return {
        "points": points,
        "legs": legs,
        "total_distance_nm": total_nm,
        "ete_min": ete_min,
        "ete_hours": ete_min / 60.0,
        "fuel": {
            "taxi_kg": taxi,
            "climb_kg": climb,
            "cruise_kg": cruise_fuel,
            "contingency_kg": contingency,
            "reserve_kg": reserve,
            "total_kg": total_fuel,
        },
        "perf": {
            "cruise_tas_kt": cruise_tas,
            "cruise_fuel_flow_kg_h": cruise_flow,
        },
    }
