from datetime import datetime
from zoneinfo import ZoneInfo


COLOMBIA_TIME_ZONE = ZoneInfo("America/Bogota")

TEAM_SHORT_NAMES = {
    "Alemania": "GER",
    "Arabia Saudita": "KSA",
    "Argelia": "ALG",
    "Argentina": "ARG",
    "Australia": "AUS",
    "Austria": "AUT",
    "Bélgica": "BEL",
    "Bosnia": "BIH",
    "Brasil": "BRA",
    "Cabo Verde": "CPV",
    "Canadá": "CAN",
    "Chequia": "CZE",
    "Colombia": "COL",
    "Corea del Sur": "KOR",
    "Costa de Marfil": "CIV",
    "Croacia": "CRO",
    "Curazao": "CUW",
    "Ecuador": "ECU",
    "Egipto": "EGY",
    "Escocia": "SCO",
    "España": "ESP",
    "Estados Unidos": "USA",
    "Francia": "FRA",
    "Ghana": "GHA",
    "Haití": "HAI",
    "Inglaterra": "ENG",
    "Irak": "IRQ",
    "Irán": "IRN",
    "Japón": "JPN",
    "Jordania": "JOR",
    "Marruecos": "MAR",
    "México": "MEX",
    "Noruega": "NOR",
    "Nueva Zelanda": "NZL",
    "Países Bajos": "NED",
    "Panamá": "PAN",
    "Paraguay": "PAR",
    "Por definir": "TBD",
    "Portugal": "POR",
    "Qatar": "QAT",
    "RD Congo": "COD",
    "Senegal": "SEN",
    "Sudáfrica": "RSA",
    "Suecia": "SWE",
    "Suiza": "SUI",
    "Túnez": "TUN",
    "Turquía": "TUR",
    "Uruguay": "URU",
    "Uzbekistán": "UZB",
}

# The fixture number mirrors the source schedule shared for the pool.
WORLD_CUP_2026_SCHEDULE = [
    (1, "México", "Sudáfrica", "2026-06-11 14:00", "group", "Mexico City"),
    (2, "Corea del Sur", "Chequia", "2026-06-11 21:00", "group", "Guadalajara"),
    (3, "Canadá", "Bosnia", "2026-06-12 14:00", "group", "Toronto"),
    (4, "Estados Unidos", "Paraguay", "2026-06-12 20:00", "group", "Los Angeles"),
    (5, "Qatar", "Suiza", "2026-06-13 14:00", "group", "San Francisco"),
    (6, "Brasil", "Marruecos", "2026-06-13 17:00", "group", "New York/New Jersey"),
    (7, "Haití", "Escocia", "2026-06-13 20:00", "group", "Boston"),
    (8, "Australia", "Turquía", "2026-06-13 23:00", "group", "Vancouver"),
    (9, "Alemania", "Curazao", "2026-06-14 12:00", "group", "Houston"),
    (10, "Países Bajos", "Japón", "2026-06-14 15:00", "group", "Dallas"),
    (11, "Costa de Marfil", "Ecuador", "2026-06-14 18:00", "group", "Philadelphia"),
    (12, "Suecia", "Túnez", "2026-06-14 21:00", "group", "Monterrey"),
    (13, "España", "Cabo Verde", "2026-06-15 11:00", "group", "Atlanta"),
    (14, "Bélgica", "Egipto", "2026-06-15 14:00", "group", "Vancouver"),
    (15, "Arabia Saudita", "Uruguay", "2026-06-15 17:00", "group", "Miami"),
    (16, "Irán", "Nueva Zelanda", "2026-06-15 20:00", "group", "Los Angeles"),
    (17, "Francia", "Senegal", "2026-06-16 14:00", "group", "New York/New Jersey"),
    (18, "Irak", "Noruega", "2026-06-16 17:00", "group", "Boston"),
    (19, "Argentina", "Argelia", "2026-06-16 20:00", "group", "Kansas City"),
    (20, "Austria", "Jordania", "2026-06-16 23:00", "group", "San Francisco"),
    (21, "Portugal", "RD Congo", "2026-06-17 12:00", "group", "Houston"),
    (22, "Inglaterra", "Croacia", "2026-06-17 15:00", "group", "Dallas"),
    (23, "Ghana", "Panamá", "2026-06-17 18:00", "group", "Toronto"),
    (24, "Uzbekistán", "Colombia", "2026-06-17 21:00", "group", "Mexico City"),
    (25, "Chequia", "Sudáfrica", "2026-06-18 11:00", "group", "Atlanta"),
    (26, "Suiza", "Bosnia", "2026-06-18 14:00", "group", "Los Angeles"),
    (27, "Canadá", "Qatar", "2026-06-18 17:00", "group", "Vancouver"),
    (28, "México", "Corea del Sur", "2026-06-18 20:00", "group", "Guadalajara"),
    (29, "Escocia", "Marruecos", "2026-06-19 17:00", "group", "Boston"),
    (30, "Estados Unidos", "Australia", "2026-06-19 14:00", "group", "Seattle"),
    (31, "Brasil", "Haití", "2026-06-19 19:30", "group", "Philadelphia"),
    (32, "Turquía", "Paraguay", "2026-06-19 22:00", "group", "San Francisco"),
    (33, "Países Bajos", "Suecia", "2026-06-20 12:00", "group", "Houston"),
    (34, "Alemania", "Costa de Marfil", "2026-06-20 15:00", "group", "Toronto"),
    (35, "Ecuador", "Curazao", "2026-06-20 22:00", "group", "Kansas City"),
    (36, "Túnez", "Japón", "2026-06-20 23:00", "group", "Monterrey"),
    (37, "España", "Arabia Saudita", "2026-06-21 11:00", "group", "Atlanta"),
    (38, "Bélgica", "Irán", "2026-06-21 14:00", "group", "Los Angeles"),
    (39, "Uruguay", "Cabo Verde", "2026-06-21 17:00", "group", "Miami"),
    (40, "Nueva Zelanda", "Egipto", "2026-06-21 20:00", "group", "Vancouver"),
    (41, "Argentina", "Austria", "2026-06-22 12:00", "group", "Dallas"),
    (42, "Francia", "Irak", "2026-06-22 16:00", "group", "Philadelphia"),
    (43, "Noruega", "Senegal", "2026-06-22 19:00", "group", "New York/New Jersey"),
    (44, "Jordania", "Argelia", "2026-06-22 22:00", "group", "San Francisco"),
    (45, "Portugal", "Uzbekistán", "2026-06-23 12:00", "group", "Houston"),
    (46, "Inglaterra", "Ghana", "2026-06-23 15:00", "group", "Boston"),
    (47, "Panamá", "Croacia", "2026-06-23 18:00", "group", "Toronto"),
    (48, "Colombia", "RD Congo", "2026-06-23 21:00", "group", "Guadalajara"),
    (49, "Suiza", "Canadá", "2026-06-24 14:00", "group", "Vancouver"),
    (50, "Bosnia", "Qatar", "2026-06-24 14:00", "group", "Seattle"),
    (51, "Escocia", "Brasil", "2026-06-24 17:00", "group", "Miami"),
    (52, "Marruecos", "Haití", "2026-06-24 17:00", "group", "Atlanta"),
    (53, "Chequia", "México", "2026-06-24 20:00", "group", "Mexico City"),
    (54, "Sudáfrica", "Corea del Sur", "2026-06-24 20:00", "group", "Monterrey"),
    (55, "Ecuador", "Alemania", "2026-06-25 15:00", "group", "New York/New Jersey"),
    (56, "Curazao", "Costa de Marfil", "2026-06-25 15:00", "group", "Philadelphia"),
    (57, "Japón", "Suecia", "2026-06-25 18:00", "group", "Dallas"),
    (58, "Túnez", "Países Bajos", "2026-06-25 18:00", "group", "Kansas City"),
    (59, "Turquía", "Estados Unidos", "2026-06-25 21:00", "group", "Los Angeles"),
    (60, "Paraguay", "Australia", "2026-06-25 21:00", "group", "San Francisco"),
    (61, "Noruega", "Francia", "2026-06-26 14:00", "group", "Boston"),
    (62, "Senegal", "Irak", "2026-06-26 14:00", "group", "Toronto"),
    (63, "Cabo Verde", "Arabia Saudita", "2026-06-26 19:00", "group", "Houston"),
    (64, "Uruguay", "España", "2026-06-26 19:00", "group", "Guadalajara"),
    (65, "Egipto", "Irán", "2026-06-26 22:00", "group", "Seattle"),
    (66, "Nueva Zelanda", "Bélgica", "2026-06-26 22:00", "group", "Vancouver"),
    (67, "Panamá", "Inglaterra", "2026-06-27 16:00", "group", "New York/New Jersey"),
    (68, "Croacia", "Ghana", "2026-06-27 16:00", "group", "Philadelphia"),
    (69, "Colombia", "Portugal", "2026-06-27 18:30", "group", "Miami"),
    (70, "RD Congo", "Uzbekistán", "2026-06-27 18:30", "group", "Atlanta"),
    (71, "Argelia", "Austria", "2026-06-27 21:00", "group", "Kansas City"),
    (72, "Jordania", "Argentina", "2026-06-27 21:00", "group", "Dallas"),
    (73, "Por definir", "Por definir", "2026-06-28 14:00", "round_32", "Los Angeles"),
    (74, "Por definir", "Por definir", "2026-06-29 14:00", "round_32", "Houston"),
    (75, "Por definir", "Por definir", "2026-06-29 15:30", "round_32", "Boston"),
    (76, "Por definir", "Por definir", "2026-06-29 20:00", "round_32", "Monterrey"),
    (77, "Por definir", "Por definir", "2026-06-30 12:00", "round_32", "Dallas"),
    (78, "Por definir", "Por definir", "2026-06-30 16:00", "round_32", "New York/New Jersey"),
    (79, "Por definir", "Por definir", "2026-06-30 20:00", "round_32", "Mexico City"),
    (80, "Por definir", "Por definir", "2026-07-01 11:00", "round_32", "Atlanta"),
    (81, "Por definir", "Por definir", "2026-07-01 15:00", "round_32", "Seattle"),
    (82, "Por definir", "Por definir", "2026-07-01 15:00", "round_32", "San Francisco"),
    (83, "Por definir", "Por definir", "2026-07-02 14:00", "round_32", "Los Angeles"),
    (84, "Por definir", "Por definir", "2026-07-02 18:00", "round_32", "Toronto"),
    (85, "Por definir", "Por definir", "2026-07-02 22:00", "round_32", "Vancouver"),
    (86, "Por definir", "Por definir", "2026-07-03 13:00", "round_32", "Dallas"),
    (87, "Por definir", "Por definir", "2026-07-03 17:00", "round_32", "Miami"),
    (88, "Por definir", "Por definir", "2026-07-03 20:30", "round_32", "Kansas City"),
    (89, "Por definir", "Por definir", "2026-07-04 12:00", "round_16", "Houston"),
    (90, "Por definir", "Por definir", "2026-07-04 16:00", "round_16", "Philadelphia"),
    (91, "Por definir", "Por definir", "2026-07-05 15:00", "round_16", "New York/New Jersey"),
    (92, "Por definir", "Por definir", "2026-07-05 19:00", "round_16", "Mexico City"),
    (93, "Por definir", "Por definir", "2026-07-06 14:00", "round_16", "Dallas"),
    (94, "Por definir", "Por definir", "2026-07-06 19:00", "round_16", "Seattle"),
    (95, "Por definir", "Por definir", "2026-07-07 11:00", "round_16", "Atlanta"),
    (96, "Por definir", "Por definir", "2026-07-07 15:00", "round_16", "Vancouver"),
    (97, "Por definir", "Por definir", "2026-07-09 15:00", "quarter", "Boston"),
    (98, "Por definir", "Por definir", "2026-07-10 14:00", "quarter", "Los Angeles"),
    (99, "Por definir", "Por definir", "2026-07-11 15:00", "quarter", "Miami"),
    (100, "Por definir", "Por definir", "2026-07-11 20:00", "quarter", "Kansas City"),
    (101, "Por definir", "Por definir", "2026-07-14 14:00", "semi", "Dallas"),
    (102, "Por definir", "Por definir", "2026-07-15 14:00", "semi", "Atlanta"),
    (103, "Por definir", "Por definir", "2026-07-18 16:00", "third", "Miami"),
    (104, "Por definir", "Por definir", "2026-07-19 14:00", "final", "New York/New Jersey"),
]


def short_name_for(team_name):
    return TEAM_SHORT_NAMES.get(team_name, team_name[:20])


def colombia_datetime(value):
    return datetime.strptime(value, "%Y-%m-%d %H:%M").replace(tzinfo=COLOMBIA_TIME_ZONE)


def load_world_cup_schedule(team_model, match_model):
    teams = {}
    created_teams = 0
    created_matches = 0
    matches = []

    for _, home_name, away_name, starts_at, stage, venue in WORLD_CUP_2026_SCHEDULE:
        for team_name in (home_name, away_name):
            if team_name not in teams:
                team, created = team_model.objects.get_or_create(
                    name=team_name,
                    defaults={"short_name": short_name_for(team_name)},
                )
                teams[team_name] = team
                created_teams += int(created)

        match_lookup = {
            "home_team": teams[home_name],
            "away_team": teams[away_name],
        }
        if home_name == "Por definir" and away_name == "Por definir":
            # Placeholder knockout games share the same teams until Admin names them.
            match_lookup.update(
                {
                    "starts_at": colombia_datetime(starts_at),
                    "stage": stage,
                    "venue": venue,
                }
            )

        match, created = match_model.objects.get_or_create(
            **match_lookup,
            defaults={
                "starts_at": colombia_datetime(starts_at),
                "status": "scheduled",
                "stage": stage,
                "venue": venue,
            },
        )
        created_matches += int(created)
        matches.append(match)

    return {
        "created_teams": created_teams,
        "created_matches": created_matches,
        "matches": matches,
    }
