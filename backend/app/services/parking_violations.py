"""Reviewer-selectable Philippine parking rules; this module performs no inference."""

from ..schemas import ParkingViolation

RA_4136_URL = "https://lawphil.net/statutes/repacts/ra1964/ra_4136_1964.html"
RA_4136_SOURCE = "Republic Act No. 4136, Section 46"
RA_4136_SECTION_52_SOURCE = "Republic Act No. 4136, Section 52"

PARKING_VIOLATIONS = (
    ParkingViolation(code="intersection", label="Parked within an intersection", description="The vehicle is stopped or parked in the intersection.", legal_basis="RA 4136, Sec. 46(a)", source_name=RA_4136_SOURCE, source_url=RA_4136_URL, scope="National rule"),
    ParkingViolation(code="crosswalk", label="Parked on a crosswalk", description="The vehicle occupies a marked pedestrian crossing.", legal_basis="RA 4136, Sec. 46(b)", source_name=RA_4136_SOURCE, source_url=RA_4136_URL, scope="National rule"),
    ParkingViolation(code="near_intersection", label="Parked too close to an intersection", description="The vehicle is within six metres of intersecting curb lines.", legal_basis="RA 4136, Sec. 46(c)", source_name=RA_4136_SOURCE, source_url=RA_4136_URL, scope="National rule — verify the six-metre distance"),
    ParkingViolation(code="fire_station_driveway", label="Blocked a fire-station driveway", description="The vehicle is within four metres of a fire-station driveway entrance.", legal_basis="RA 4136, Sec. 46(d)", source_name=RA_4136_SOURCE, source_url=RA_4136_URL, scope="National rule — verify the four-metre distance"),
    ParkingViolation(code="fire_hydrant", label="Parked near a fire hydrant", description="The vehicle is within four metres of a fire hydrant.", legal_basis="RA 4136, Sec. 46(e)", source_name=RA_4136_SOURCE, source_url=RA_4136_URL, scope="National rule — verify the four-metre distance"),
    ParkingViolation(code="private_driveway", label="Blocked a private driveway", description="The vehicle is parked in front of a private driveway.", legal_basis="RA 4136, Sec. 46(f)", source_name=RA_4136_SOURCE, source_url=RA_4136_URL, scope="National rule"),
    ParkingViolation(code="double_parking", label="Double parked", description="The vehicle is on the roadway side of a vehicle already stopped or parked at the curb or highway edge.", legal_basis="RA 4136, Sec. 46(g)", source_name=RA_4136_SOURCE, source_url=RA_4136_URL, scope="National rule"),
    ParkingViolation(code="no_parking_sign", label="Parked where an official sign prohibits parking", description="An official no-parking sign applies to the location.", legal_basis="RA 4136, Sec. 46(h)", source_name=RA_4136_SOURCE, source_url=RA_4136_URL, scope="National rule — confirm the sign and its coverage"),
    ParkingViolation(code="sidewalk", label="Parked on a sidewalk/curb", description="The vehicle is parked on or along a sidewalk, path, or alley not intended for vehicular traffic or parking.", legal_basis="RA 4136, Sec. 52", source_name=RA_4136_SECTION_52_SOURCE, source_url=RA_4136_URL, scope="National rule — confirm the area is not intended for vehicle traffic or parking"),
)


def selected_violations(codes: list[str]) -> list[ParkingViolation]:
    by_code = {item.code: item for item in PARKING_VIOLATIONS}
    unknown = sorted(set(codes) - by_code.keys())
    if unknown:
        raise ValueError(f"Unknown parking-violation code: {', '.join(unknown)}")
    return [by_code[code] for code in dict.fromkeys(codes)]
