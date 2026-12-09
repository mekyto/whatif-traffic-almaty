"""Demo road segments on real Almaty streets. All traffic parameters are synthetic.

Nodes A-I represent real intersection names, not GPS/map measurements.
Lengths, capacities, green ratios, and demand are approximate teaching inputs.
"""

INTERSECTIONS = {
    "A": "пр. Абая × пр. Сейфуллина",
    "B": "пр. Абая × ул. Байтурсынова",
    "C": "пр. Абая × ул. Ауэзова",
    "D": "ул. Сатпаева × пр. Сейфуллина",
    "E": "ул. Сатпаева × ул. Байтурсынова",
    "F": "ул. Сатпаева × ул. Ауэзова",
    "G": "ул. Толе би × пр. Сейфуллина",
    "H": "ул. Толе би × ул. Байтурсынова",
    "I": "ул. Толе би × ул. Ауэзова",
}

# Each entry represents a road segment BETWEEN two named intersections.
# Connections are treated as two-way in this simplified simulator.
ROADS = [
    {"id": 1, "name": "пр. Абая (Сейфуллина — Байтурсынова)", "source": "A", "target": "B", "length_km": 1.0, "speed_kmh": 40, "lanes": 2, "capacity": 1200, "green_ratio": 0.6},
    {"id": 2, "name": "пр. Абая (Байтурсынова — Ауэзова)", "source": "B", "target": "C", "length_km": 1.2, "speed_kmh": 40, "lanes": 3, "capacity": 1300, "green_ratio": 0.6},
    {"id": 3, "name": "пр. Сейфуллина (Абая — Сатпаева)", "source": "A", "target": "D", "length_km": 0.9, "speed_kmh": 40, "lanes": 3, "capacity": 1500, "green_ratio": 0.6},
    {"id": 4, "name": "ул. Байтурсынова (Абая — Сатпаева)", "source": "B", "target": "E", "length_km": 0.9, "speed_kmh": 40, "lanes": 2, "capacity": 1000, "green_ratio": 0.6},
    {"id": 5, "name": "ул. Ауэзова (Абая — Сатпаева)", "source": "C", "target": "F", "length_km": 0.9, "speed_kmh": 40, "lanes": 2, "capacity": 1100, "green_ratio": 0.6},
    {"id": 6, "name": "ул. Сатпаева (Сейфуллина — Байтурсынова)", "source": "D", "target": "E", "length_km": 1.0, "speed_kmh": 40, "lanes": 2, "capacity": 1200, "green_ratio": 0.6},
    {"id": 7, "name": "ул. Сатпаева (Байтурсынова — Ауэзова)", "source": "E", "target": "F", "length_km": 1.2, "speed_kmh": 40, "lanes": 2, "capacity": 1200, "green_ratio": 0.6},
    {"id": 8, "name": "пр. Сейфуллина (Сатпаева — Толе би)", "source": "D", "target": "G", "length_km": 1.4, "speed_kmh": 45, "lanes": 3, "capacity": 1400, "green_ratio": 0.6},
    {"id": 9, "name": "ул. Байтурсынова (Сатпаева — Толе би)", "source": "E", "target": "H", "length_km": 1.4, "speed_kmh": 40, "lanes": 2, "capacity": 950, "green_ratio": 0.6},
    {"id": 10, "name": "ул. Ауэзова (Сатпаева — Толе би)", "source": "F", "target": "I", "length_km": 1.5, "speed_kmh": 40, "lanes": 2, "capacity": 1050, "green_ratio": 0.6},
    {"id": 11, "name": "ул. Толе би (Сейфуллина — Байтурсынова)", "source": "G", "target": "H", "length_km": 1.0, "speed_kmh": 40, "lanes": 3, "capacity": 1400, "green_ratio": 0.6},
    {"id": 12, "name": "ул. Толе би (Байтурсынова — Ауэзова)", "source": "H", "target": "I", "length_km": 1.2, "speed_kmh": 40, "lanes": 3, "capacity": 1450, "green_ratio": 0.6},
]

# Synthetic number of vehicles per hour between intersection pairs.
DEMANDS = [
    {"id": 1, "origin": "A", "destination": "I", "vehicles": 850},
    {"id": 2, "origin": "G", "destination": "C", "vehicles": 700},
    {"id": 3, "origin": "A", "destination": "C", "vehicles": 480},
    {"id": 4, "origin": "G", "destination": "I", "vehicles": 350},
    {"id": 5, "origin": "B", "destination": "H", "vehicles": 650},
    {"id": 6, "origin": "C", "destination": "G", "vehicles": 500},
    {"id": 7, "origin": "A", "destination": "E", "vehicles": 420},
    {"id": 8, "origin": "B", "destination": "I", "vehicles": 380},
]
