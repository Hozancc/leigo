import pandas as pd

# Load GTFS once
stops = pd.read_csv("data/stops.txt", dtype={"stop_id": str})
stop_times = pd.read_csv("data/stop_times.txt", dtype={"stop_id": str})
trips = pd.read_csv(
    "data/trips.txt",
    dtype={"trip_id": str, "route_id": str, "shape_id": str},
    low_memory=False
)

routes = pd.read_csv("data/routes.txt", dtype={"route_id": str})
shapes = pd.read_csv(
    "data/shapes.txt",
    dtype={"shape_id": str},
    low_memory=False
)



def get_routes_leiden_centraal_to_science_campus():
    # Leiden Centraal stops
    lc_stops = stops[
        stops["stop_name"].str.contains("Leiden Centraal", case=False, na=False)
    ]
    lc_ids = set(lc_stops["stop_id"])

    # University stops
    uni_stops = stops[
        stops["stop_name"].str.contains("Leiden|Oegstgeest", case=False, na=False)
        &
        stops["stop_name"].str.contains("Bio|Science|Gorlaeus|Campus", case=False, na=False)
    ]
    uni_ids = set(uni_stops["stop_id"])

    # Trips
    trips_at_lc = set(
        stop_times[stop_times["stop_id"].isin(lc_ids)]["trip_id"]
    )
    trips_to_uni = set(
        stop_times[stop_times["stop_id"].isin(uni_ids)]["trip_id"]
    )

    valid_trips = trips_at_lc & trips_to_uni

    # Routes
    route_ids = trips[
        trips["trip_id"].isin(valid_trips)
    ]["route_id"].unique()

    result = routes[
        routes["route_id"].isin(route_ids)
    ][["route_id", "route_short_name", "route_long_name"]]

    return (
        result.drop_duplicates()
        .sort_values("route_short_name")
        .to_dict(orient="records")
    )


def get_route_shape_points(route_id: str):
    """
    Returns ordered (lat, lon) points for drawing a bus route on the map.
    """

    # 1️⃣ get one trip for this route
    trip_row = trips.loc[trips["route_id"] == route_id].head(1)

    if trip_row.empty:
        return []

    shape_id = trip_row.iloc[0]["shape_id"]

    # 2️⃣ get shape points
    shape_points = (
        shapes.loc[shapes["shape_id"] == shape_id]
        .sort_values("shape_pt_sequence")
    )

    if shape_points.empty:
        return []

    # 3️⃣ return list of (lat, lon)
    return list(
        zip(
            shape_points["shape_pt_lat"],
            shape_points["shape_pt_lon"]
        )
    )
