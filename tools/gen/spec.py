"""Kestrel DC-1: the full truth the evidence pack is generated from.

FICTIONAL SAMPLE PROJECT. Every company, product, model, serial and person is invented.
This file is the machine form of docs/WORLD.md. It holds both the plan and what is really
on site, so the agent must never read it (or anything under tools/gen or answer_key).
The agent sees only evidence/.
"""

PROJECT = {
    "name": "Kestrel DC-1",
    "client": "Kestrel Digital Infra (fictional)",
    "contractor": "Meridian Build (fictional)",
    "location": "Navi Mumbai (fictional project)",
    "today": "2026-12-07",
    "pm": "PM-01",              # people by role/device only
    "super": "SUP-02",
    "storekeeper": "STK-03",
}
FICTIONAL = "FICTIONAL SAMPLE PROJECT - all names, models and serials are invented"

# Footprint 60 m x 36 m per level; rect = (x, y, w, h) in metres, origin top-left.
ROOMS = [
    ("L1", "G-01", "Gate and loading bay", (0, 0, 14, 14)),
    ("L1", "G-03", "Store yard, bays A-D", (0, 14, 14, 22)),
    ("L1", "E-101", "Main electrical room", (14, 0, 16, 16)),
    ("L1", "T-101", "Transformer yard", (30, 0, 16, 16)),
    ("L1", "Y-101", "Generator yard", (46, 0, 14, 20)),
    ("L1", "F-101", "Fire pump room", (46, 20, 14, 16)),
    ("L1", "C-100", "Core and lobby", (14, 16, 32, 20)),
    ("L2", "DH-201", "Data hall 1", (0, 0, 36, 36)),
    ("L2", "U-201", "UPS room A", (36, 0, 12, 18)),
    ("L2", "B-201", "Battery room A", (48, 0, 12, 18)),
    ("L2", "E-201", "Electrical room L2", (36, 18, 24, 18)),
    ("L3", "DH-301", "Data hall 2", (0, 0, 36, 36)),
    ("L3", "U-301", "UPS room B", (36, 0, 12, 18)),
    ("L3", "B-301", "Battery room B", (48, 0, 12, 18)),
    ("L3", "P-301", "Plant room 301", (36, 18, 24, 18)),
    ("L4", "R-400", "Open roof", (0, 0, 20, 36)),
    ("L4", "P-401", "Plant room 401 (roof)", (20, 0, 40, 36)),
]
STORE_BAYS = {"A": (0, 17, 7, 9.5), "B": (7, 17, 7, 9.5), "C": (0, 26.5, 7, 9.5), "D": (7, 26.5, 7, 9.5)}

MAKERS = {
    "Voltaris": "switchgear", "Ferrum": "transformers", "Arka Power": "generators",
    "Kavach": "UPS and batteries", "Polar Kinetics": "chillers and pumps", "AeroFlux": "CRAH units",
}

# Planned equipment. pos = centre (x, y) on its level plan, size = (w, d) metres.
# serial = serial of the unit the vendor actually built for this tag (None = no unit exists).
EQUIPMENT = [
    # tag,        item,                         po,       maker,           model,      serial,        room,     pos,        size,     drawing
    ("SWG-MV-01", "11 kV switchgear",           "PO-101", "Voltaris",      "VMX-11",   "VLT-26-0193", "E-101",  (22, 5),    (6, 1.2), "E-101"),
    ("TX-01",     "2.5 MVA transformer",        "PO-102", "Ferrum",        "FT-2500",  "FER-25-0871", "T-101",  (35, 8),    (3, 2),   "E-101"),
    ("TX-02",     "2.5 MVA transformer",        "PO-102", "Ferrum",        "FT-2500",  "FER-25-0872", "T-101",  (41, 8),    (3, 2),   "E-101"),
    ("GEN-01",    "2 MW diesel generator",      "PO-103", "Arka Power",    "AG-2000",  "AP-G-2611",   "Y-101",  (53, 5),    (8, 2.5), "E-101"),
    ("GEN-02",    "2 MW diesel generator",      "PO-103", "Arka Power",    "AG-2000",  "AP-G-2612",   "Y-101",  (53, 14),   (8, 2.5), "E-101"),
    ("SWG-LV-201","415 V main switchboard",     "PO-110", "Voltaris",      "VL-415",   "VLT-26-0418", "E-201",  (48, 24),   (5, 1),   "E-201"),
    ("UPS-A1",    "1 MW UPS",                   "PO-110", "Kavach",        "KU-1000",  "KV-U-5531",   "U-201",  (42, 9),    (3, 1),   "E-201"),
    ("UPS-B1",    "1 MW UPS",                   "PO-110", "Kavach",        "KU-1000",  "KV-U-5532",   "U-301",  (42, 9),    (3, 1),   "E-301"),
    ("BATT-A",    "UPS battery string",         "PO-111", "Kavach",        "KB-480",   "KV-B-7710",   "B-201",  (54, 9),    (6, 1),   "E-201"),
    ("BATT-B",    "UPS battery string",         "PO-111", "Kavach",        "KB-480",   "KV-B-7711",   "B-301",  (54, 9),    (6, 1),   "E-301"),
    ("CH-1",      "800 kW air-cooled chiller",  "PO-118", "Polar Kinetics","PK-CH800", "PK-C-3301",   "P-301",  (43, 23),   (6, 2.5), "M-301"),
    ("CH-2",      "800 kW air-cooled chiller",  "PO-118", "Polar Kinetics","PK-CH800", "PK-C-3302",   "P-401",  (30, 10),   (6, 2.5), "M-401"),
    ("CH-3",      "800 kW air-cooled chiller",  "PO-118", "Polar Kinetics","PK-CH800", "PK-C-3303",   "P-401",  (30, 24),   (6, 2.5), "M-401"),
    ("CHWP-1",    "Chilled water pump 75 kW",   "PO-118", "Polar Kinetics","PK-P75",   "PK-P-4401",   "P-301",  (52, 31),   (1.5, 1), "M-301"),
    ("CHWP-2",    "Chilled water pump 75 kW",   "PO-118", "Polar Kinetics","PK-P75",   "PK-P-4402",   "P-301",  (55, 31),   (1.5, 1), "M-301"),
    ("CHWP-3",    "Chilled water pump 75 kW",   "PO-118", "Polar Kinetics","PK-P75",   "PK-P-4403",   "P-401",  (45, 10),   (1.5, 1), "M-401"),
    ("CHWP-4",    "Chilled water pump 75 kW",   "PO-118", "Polar Kinetics","PK-P75",   "PK-P-4404",   "P-401",  (48, 10),   (1.5, 1), "M-401"),
    ("CRAH-201",  "CRAH unit 150 kW",           "PO-121", "AeroFlux",      "AX-150",   "AFX-26-1021", "DH-201", (6, 2),     (2.5, 1), "M-201"),
    ("CRAH-202",  "CRAH unit 150 kW",           "PO-121", "AeroFlux",      "AX-150",   "AFX-26-1022", "DH-201", (14, 2),    (2.5, 1), "M-201"),
    ("CRAH-203",  "CRAH unit 150 kW",           "PO-121", "AeroFlux",      "AX-150",   "AFX-26-1023", "DH-201", (22, 2),    (2.5, 1), "M-201"),
    ("CRAH-204",  "CRAH unit 150 kW",           "PO-121", "AeroFlux",      "AX-150",   "AFX-26-1024", "DH-201", (30, 2),    (2.5, 1), "M-201"),
    ("CRAH-301",  "CRAH unit 150 kW",           "PO-121", "AeroFlux",      "AX-150",   "AFX-26-1031", "DH-301", (6, 2),     (2.5, 1), "M-302"),
    ("CRAH-302",  "CRAH unit 150 kW",           "PO-121", "AeroFlux",      "AX-150",   None,          "DH-301", (14, 2),    (2.5, 1), "M-302"),
    ("CRAH-303",  "CRAH unit 150 kW",           "PO-121", "AeroFlux",      "AX-150",   "AFX-26-0933", "DH-301", (22, 2),    (2.5, 1), "M-302"),
    ("CRAH-304",  "CRAH unit 150 kW",           "PO-121", "AeroFlux",      "AX-150",   None,          "DH-301", (30, 2),    (2.5, 1), "M-302"),
    ("FP-01",     "Electric fire pump 2850 L/min @ 7 bar", None, None,     None,       None,          "F-101",  (53, 28),   (2, 1),   "F-101"),
]
EQ = {e[0]: dict(zip(["tag", "item", "po", "maker", "model", "serial", "room", "pos", "size", "drawing"], e)) for e in EQUIPMENT}

# What is physically on each unit (nameplate) where that differs from the PO.
NAMEPLATE_MODEL = {"CRAH-202": "AX-150E", "CRAH-303": "AX-120"}           # D1 (approved equal), P3 (wrong)
RATING = {"AX-150": "150 kW", "AX-150E": "150 kW", "AX-120": "120 kW", "PK-CH800": "800 kW", "PK-P75": "75 kW",
          "KU-1000": "1000 kW", "KB-480": "480 VDC", "VL-415": "415 V 4000 A", "VMX-11": "11 kV 1250 A",
          "FT-2500": "2500 kVA 11/0.415 kV", "AG-2000": "2000 kWe 415 V"}

DRAWINGS = {   # sheet: (title, level, rooms shown)
    "A-101": ("Level 1 general arrangement", "L1", None),
    "A-102": ("Level 2 general arrangement", "L2", None),
    "A-103": ("Level 3 general arrangement", "L3", None),
    "A-104": ("Level 4 (roof) general arrangement", "L4", None),
    "E-101": ("HV and standby power - equipment schedule", "L1", ["E-101", "T-101", "Y-101"]),
    "E-201": ("L2 LV, UPS and battery - equipment schedule", "L2", ["E-201", "U-201", "B-201"]),
    "E-301": ("L3 UPS and battery - equipment schedule", "L3", ["U-301", "B-301"]),
    "M-201": ("Data hall 1 cooling - equipment schedule", "L2", ["DH-201"]),
    "M-301": ("Plant room 301 - equipment schedule", "L3", ["P-301"]),
    "M-302": ("Data hall 2 cooling - equipment schedule", "L3", ["DH-301"]),
    "M-401": ("Roof plant room 401 - equipment schedule", "L4", ["P-401"]),
    "F-101": ("Fire pump room - equipment schedule", "L1", ["F-101"]),
}

VENDORS = {
    "PO-101": ("Voltaris Switchgear Pvt Ltd (fictional)", "2026-08-12"),
    "PO-102": ("Ferrum Transformers Ltd (fictional)", "2026-08-14"),
    "PO-103": ("Arka Power Systems (fictional)", "2026-08-20"),
    "PO-110": ("Sahyadri Electrical Supply (fictional)", "2026-09-02"),
    "PO-111": ("Kavach Energy Storage (fictional)", "2026-09-03"),
    "PO-118": ("Polar Kinetics India (fictional)", "2026-09-18"),
    "PO-121": ("AeroFlux Climate (fictional)", "2026-09-25"),
}
UNIT_PRICE_INR = {"VMX-11": 18_500_000, "FT-2500": 9_800_000, "AG-2000": 31_000_000, "VL-415": 7_200_000,
                  "KU-1000": 14_500_000, "KB-480": 6_900_000, "PK-CH800": 16_800_000, "PK-P75": 1_150_000,
                  "AX-150": 2_600_000}

# Delivery tickets as printed and signed. These are what the paperwork CLAIMS.
# lines: (tag, description, qty, serial or None)
TICKETS = [
    {"no": "DT-0405", "po": "PO-101", "date": "2026-11-20", "time": "10:40", "vehicle": "MH-43-BX-2210",
     "deliver_to": "E-101", "lines": [("SWG-MV-01", "11 kV switchgear VMX-11, 5 panels", 1, "VLT-26-0193")]},
    {"no": "DT-0412", "po": "PO-102", "date": "2026-11-23", "time": "09:15", "vehicle": "MH-04-KT-7781",
     "deliver_to": "T-101", "lines": [("TX-01", "Transformer FT-2500 2.5 MVA", 1, "FER-25-0872")]},   # P7 swapped
    {"no": "DT-0413", "po": "PO-102", "date": "2026-11-23", "time": "11:50", "vehicle": "MH-04-KT-7781",
     "deliver_to": "T-101", "lines": [("TX-02", "Transformer FT-2500 2.5 MVA", 1, "FER-25-0871")]},   # P7 swapped
    {"no": "DT-0419", "po": "PO-103", "date": "2026-11-25", "time": "14:05", "vehicle": "MH-46-AP-0932",
     "deliver_to": "Y-101", "lines": [("GEN-01", "Generator AG-2000 2 MW", 1, "AP-G-2611"),
                                      ("GEN-02", "Generator AG-2000 2 MW", 1, "AP-G-2612")]},
    {"no": "DT-0424", "po": "PO-110", "date": "2026-11-26", "time": "08:30", "vehicle": "MH-43-SE-1145",
     "deliver_to": "Store bay A", "lines": [("SWG-LV-201", "Main switchboard VL-415", 1, "VLT-26-0418")]},   # D2
    {"no": "DT-0426", "po": "PO-110", "date": "2026-11-27", "time": "10:10", "vehicle": "MH-43-SE-1145",
     "deliver_to": "Store bay B", "lines": [("UPS-A1", "UPS KU-1000 1 MW", 1, "KV-U-5531"),
                                            ("UPS-B1", "UPS KU-1000 1 MW", 1, "KV-U-5532")]},
    {"no": "DT-0428", "po": "PO-111", "date": "2026-11-27", "time": "15:30", "vehicle": "MH-12-KV-4410",
     "deliver_to": "B-201", "lines": [("BATT-A", "Battery string KB-480, 40 cabinets", 1, "KV-B-7710")]},
    {"no": "DT-0431", "po": "PO-121", "date": "2026-11-30", "time": "09:20", "vehicle": "MH-43-AF-6620",
     "deliver_to": "DH-201", "lines": [(f"CRAH-20{i}", "CRAH unit AX-150", 1, f"AFX-26-102{i}") for i in range(1, 5)]},
    {"no": "DT-0438", "po": "PO-121", "date": "2026-12-01", "time": "16:45", "vehicle": "MH-43-AF-6620",
     "deliver_to": "DH-201", "lines": [(f"CRAH-20{i}", "CRAH unit AX-150", 1, f"AFX-26-102{i}") for i in range(1, 5)]},  # P8 duplicate
    {"no": "DT-0444", "po": "PO-118", "date": "2026-12-03", "time": "07:55", "vehicle": "MH-04-PK-3390",
     "deliver_to": "Crane lift L3/L4", "lines": [("CH-1", "Chiller PK-CH800", 1, "PK-C-3301"),
                                                 ("CH-2", "Chiller PK-CH800", 1, "PK-C-3302"),
                                                 ("CH-3", "Chiller PK-CH800", 1, "PK-C-3303")]},
    {"no": "DT-0451", "po": "PO-121", "date": "2026-12-04", "time": "13:10", "vehicle": "MH-43-AF-6620",
     "deliver_to": "DH-301", "lines": [("CRAH-301", "CRAH unit AX-150", 1, "AFX-26-1031"),
                                       ("CRAH-303", "CRAH unit AX-150", 1, "AFX-26-0933")]},
    {"no": "DT-0457", "po": "PO-118", "date": "2026-12-05", "time": "11:25", "vehicle": "MH-04-PK-3391",
     "deliver_to": "Store bay C", "lines": [("CHWP-1..4", "Chilled water pump PK-P75", 4, None)]},   # P2: only 3 came
]
# Received-by on every ticket is the storekeeper's role ID; DT-0457 was signed clean.

SUBMITTALS = [  # id, po, item, proposed model, status, date, note
    ("SUB-101-01", "PO-101", "11 kV switchgear", "Voltaris VMX-11", "Approved", "2026-08-30", ""),
    ("SUB-102-01", "PO-102", "2.5 MVA transformers", "Ferrum FT-2500", "Approved", "2026-09-01", ""),
    ("SUB-103-01", "PO-103", "2 MW generators", "Arka Power AG-2000", "Approved", "2026-09-05", ""),
    ("SUB-110-01", "PO-110", "415 V main switchboard", "Voltaris VL-415", "Approved", "2026-09-20", ""),
    ("SUB-110-02", "PO-110", "1 MW UPS", "Kavach KU-1000", "Approved", "2026-09-22", ""),
    ("SUB-111-01", "PO-111", "Battery strings", "Kavach KB-480", "Approved as noted", "2026-09-24",
     "Provide spill trays per cabinet"),
    ("SUB-118-01", "PO-118", "Chillers", "Polar Kinetics PK-CH800", "Approved", "2026-10-06", ""),
    ("SUB-118-02", "PO-118", "Chilled water pumps", "Polar Kinetics PK-P75", "Approved", "2026-10-06", ""),
    ("SUB-121-01", "PO-121", "CRAH units", "AeroFlux AX-150", "Approved", "2026-10-12", ""),
    ("SUB-121-02", "PO-121", "CRAH units - equal", "AeroFlux AX-150E", "Approved", "2026-11-02",
     "AX-150E accepted as equal to AX-150 (EC fans, same 150 kW duty). Applies to all PO-121 units."),
    ("SUB-121-03", "PO-121", "CRAH units - alternate", "AeroFlux AX-120", "Rejected", "2026-11-09",
     "120 kW duty below design load. Not accepted."),
]

SCHEDULE = [  # id, task, room, equipment, start, finish, status, pct
    ("T-010", "Set and level 11 kV switchgear", "E-101", "SWG-MV-01", "2026-11-21", "2026-11-24", "Complete", 100),
    ("T-012", "Set transformers on plinths", "T-101", "TX-01;TX-02", "2026-11-24", "2026-11-26", "Complete", 100),
    ("T-014", "Receive generators in yard", "Y-101", "GEN-01;GEN-02", "2026-11-25", "2026-11-26", "Complete", 100),
    ("T-020", "Set 415 V main switchboard", "E-201", "SWG-LV-201", "2026-11-30", "2026-12-02", "Complete", 100),
    ("T-022", "Set UPS A", "U-201", "UPS-A1", "2026-11-30", "2026-12-01", "Complete", 100),
    ("T-023", "Set UPS B", "U-301", "UPS-B1", "2026-11-30", "2026-12-01", "Complete", 100),
    ("T-024", "Install battery string A", "B-201", "BATT-A", "2026-11-28", "2026-11-30", "Complete", 100),
    ("T-025", "Install battery string B", "B-301", "BATT-B", "2026-12-09", "2026-12-11", "Not started", 0),
    ("T-030", "Install CRAH-201..204", "DH-201", "CRAH-201;CRAH-202;CRAH-203;CRAH-204", "2026-12-01", "2026-12-03", "Complete", 100),
    ("T-031", "Lift chillers to L3 and L4", "P-301;P-401", "CH-1;CH-2;CH-3", "2026-12-03", "2026-12-05", "Complete", 100),
    ("T-032", "Set CH-1 on L3 pad", "P-301", "CH-1", "2026-12-04", "2026-12-05", "Complete", 100),
    ("T-033", "Set CH-3 on L4 pad", "P-401", "CH-3", "2026-12-05", "2026-12-05", "Complete", 100),
    ("T-034", "Set CH-2 on L4 pad", "P-401", "CH-2", "2026-12-08", "2026-12-08", "Not started", 0),
    ("T-035", "Commission L3 chilled water loop", "P-301", "CH-1;CHWP-1;CHWP-2", "2026-12-08", "2026-12-09", "Not started", 0),
    ("T-036", "Install CRAH-301..304", "DH-301", "CRAH-301;CRAH-302;CRAH-303;CRAH-304", "2026-12-08", "2026-12-10", "Not started", 0),
    ("T-037", "Terminate SWG-LV-201 outgoing cables", "E-201", "SWG-LV-201", "2026-12-08", "2026-12-09", "Not started", 0),
    ("T-038", "Pre-commission UPS-A1", "U-201", "UPS-A1", "2026-12-08", "2026-12-08", "Not started", 0),
    ("T-040", "Fire pump set and test", "F-101", "FP-01", "2026-12-14", "2026-12-16", "Not started", 0),
]

EMAILS = [
    {"file": "2026-11-28_kavach_dispatch.eml", "from": "dispatch@kavach-energy.example", "date": "2026-11-28 17:42",
     "subject": "PO-111 delivery confirmation - battery string B",
     "body": "Dear Site Team,\n\nPlease note battery string BATT-B (KB-480, serial KV-B-7711) against PO-111 "
             "was delivered to site on 28 Nov 2026.\n\nKindly share the signed delivery note for our records.\n\n"
             "Regards,\nDispatch Desk\nKavach Energy Storage (fictional)"},
    {"file": "2026-12-04_aeroflux_second_lot.eml", "from": "projects@aeroflux.example", "date": "2026-12-04 18:05",
     "subject": "RE: PO-121 CRAH units for Data Hall 2 - second lot",
     "body": "Hi,\n\nFirst lot (2 units) for Data Hall 2 left our works today. The second lot, CRAH-302 and "
             "CRAH-304, is now expected on site on 15 Dec 2026 due to an EC fan backorder.\n\n"
             "Apologies for the delay.\n\nProject Desk\nAeroFlux Climate (fictional)"},
    {"file": "2026-12-04_polar_dispatch.eml", "from": "logistics@polarkinetics.example", "date": "2026-12-04 09:30",
     "subject": "PO-118 dispatch - chilled water pumps",
     "body": "Dear Customer,\n\nChilled water pumps PK-P75 x 4 nos against PO-118 are dispatched today "
             "on vehicle MH-04-PK-3391. Expected at site 5 Dec 2026.\n\nLogistics\nPolar Kinetics India (fictional)"},
    {"file": "2026-11-25_voltaris_dispatch.eml", "from": "orders@voltaris.example", "date": "2026-11-25 12:14",
     "subject": "PO-110 switchboard dispatch",
     "body": "Hello,\n\nMain switchboard VL-415 (serial VLT-26-0418) has been dispatched via Sahyadri Electrical "
             "Supply. Please arrange unloading on 26 Nov.\n\nOrders Team\nVoltaris Switchgear (fictional)"},
    # Added 6 Dec: ordinary site mail, nothing planted.
    {"file": "2026-12-05_arka_commissioning.eml", "from": "service@arkapower.example", "date": "2026-12-05 15:20",
     "subject": "PO-103 generators - commissioning visit",
     "body": "Dear Site Team,\n\nOur commissioning engineer will be on site on 10 Dec 2026 for pre-start checks and the "
             "load bank test of GEN-01 and GEN-02. Please keep 2,000 litres of diesel and the load bank ready by then.\n\n"
             "Service Desk\nArka Power Systems (fictional)"},
    {"file": "2026-12-06_sahyadri_glands.eml", "from": "sales@sahyadri-elec.example", "date": "2026-12-06 12:40",
     "subject": "PO-110 - cable glands for UPS-A1",
     "body": "Hello,\n\nThe input-side cable glands for UPS-A1 are packed and leave our Turbhe store on Monday morning, "
             "7 Dec 2026. Our driver will call the store keeper before arrival.\n\nSales\nSahyadri Electrical Supply (fictional)"},
]

# Vendor invoices (added 6 Dec), what Amber is asked to pay. lines: (delivery ticket, tags, description, qty, unit INR).
# They bill what the paperwork claims: AeroFlux bills the duplicate ticket (P8) a second time, Polar Kinetics bills
# the pump that never came (P2), Kavach bills the battery string nobody has seen (P5).
INVOICES = [
    {"no": "FTL-INV-0391", "po": "PO-102", "date": "2026-11-24",
     "lines": [("DT-0412, DT-0413", ["TX-01", "TX-02"], "Transformer FT-2500 2.5 MVA", 2, 9_800_000)]},
    {"no": "KES-INV-0778", "po": "PO-111", "date": "2026-11-29",
     "lines": [("DT-0428", ["BATT-A"], "Battery string KB-480", 1, 6_900_000),
               ("Dispatch 28 Nov", ["BATT-B"], "Battery string KB-480", 1, 6_900_000)]},
    {"no": "AFX-INV-2611", "po": "PO-121", "date": "2026-12-04",
     "lines": [("DT-0431", ["CRAH-201", "CRAH-202", "CRAH-203", "CRAH-204"], "CRAH unit AX-150", 4, 2_600_000),
               ("DT-0438", ["CRAH-201", "CRAH-202", "CRAH-203", "CRAH-204"], "CRAH unit AX-150", 4, 2_600_000),
               ("DT-0451", ["CRAH-301", "CRAH-303"], "CRAH unit AX-150", 2, 2_600_000)]},
    {"no": "PKI-INV-0412", "po": "PO-118", "date": "2026-12-05",
     "lines": [("DT-0444", ["CH-1", "CH-2", "CH-3"], "Chiller PK-CH800", 3, 16_800_000),
               ("DT-0457", ["CHWP-1", "CHWP-2", "CHWP-3", "CHWP-4"], "Chilled water pump PK-P75", 4, 1_150_000)]},
]

# What a camera on site really saw. Each shot becomes one rendered photo.
# kind: nameplate (close-up of one unit), room (wide), crates, empty.
# Every unit carries a stencilled tag label; nameplate text = maker/model/serial/rating from reality.
PHOTOS = [
    # id/time,                 device,  room,     kind,        subjects
    ("2026-11-24 15:02", "PH-11", "E-101",  "nameplate", ["SWG-MV-01"]),
    ("2026-11-26 10:31", "PH-07", "Y-101",  "crate",     ["GEN-01"]),             # D3: crate stencil "GEN 1"
    ("2026-11-28 16:48", "PH-07", "B-201",  "room",      ["BATT-A"]),             # last evidence for B-201 (P9)
    ("2026-12-01 11:20", "PH-11", "U-201",  "nameplate", ["UPS-A1"]),
    ("2026-12-01 11:44", "PH-11", "U-301",  "nameplate", ["UPS-B1"]),
    ("2026-12-02 17:10", "PH-07", "E-201",  "nameplate", ["SWG-LV-201"]),         # D2: newest evidence wins
    ("2026-12-03 10:02", "PH-11", "DH-201", "room",      ["CRAH-201", "CRAH-202", "CRAH-203", "CRAH-204"]),
    ("2026-12-03 10:06", "PH-11", "DH-201", "nameplate", ["CRAH-202"]),           # D1: AX-150E
    ("2026-12-03 10:09", "PH-11", "DH-201", "nameplate", ["CRAH-204"]),
    ("2026-12-03 14:40", "PH-07", "F-101",  "empty",     []),                     # P6: empty plinth
    ("2026-12-04 09:12", "PH-11", "T-101",  "nameplate", ["TX-01"]),              # P7
    ("2026-12-04 09:15", "PH-11", "T-101",  "nameplate", ["TX-02"]),              # P7
    ("2026-12-05 08:41", "PH-11", "P-301",  "nameplate", ["CH-1"]),
    ("2026-12-05 08:47", "PH-11", "P-301",  "nameplate", ["CH-2"]),               # P1: CH-2 in P-301
    ("2026-12-05 09:30", "PH-11", "P-401",  "nameplate", ["CH-3"]),
    ("2026-12-05 11:31", "PH-07", "G-01",   "crates",    ["CHWP-1", "CHWP-2", "CHWP-3"]),   # P2: unload shows 3
    ("2026-12-05 15:05", "PH-11", "DH-301", "room",      ["CRAH-301", "CRAH-303"]),
    ("2026-12-05 15:08", "PH-11", "DH-301", "nameplate", ["CRAH-303"]),           # P3: AX-120
    ("2026-12-05 15:11", "PH-11", "DH-301", "nameplate", ["CRAH-301"]),
    ("2026-12-06 10:20", "PH-07", "G-03",   "crates",    ["CHWP-1", "CHWP-2", "CHWP-3"]),   # P10: still in bay C
    # Added 6 Dec: routine coverage, so the only room left unseen for long is B-201 (P9). Nothing new is planted.
    ("2026-12-05 16:20", "PH-07", "E-101",  "nameplate", ["SWG-MV-01"]),
    ("2026-12-06 09:40", "PH-11", "Y-101",  "nameplate", ["GEN-02"]),
    ("2026-12-06 11:05", "PH-11", "P-401",  "empty",     []),                     # CH-2's roof pad is still empty (backs P1)
]
CRATE_STENCIL = {"GEN-01": "GEN 1"}   # D3
SEEN_POS = {"CH-2": (43, 31)}          # P1: CH-2 really sits in P-301, south of CH-1
STORE_BAY_OF = {"CHWP-1": "C", "CHWP-2": "C", "CHWP-3": "C"}

# Synthetic voices only (ElevenLabs). Speakers by role.
WALK_DATE = "2026-12-04 14:00"
WALK = [  # speaker, line
    ("PM", "Okay, recording's on. Site walk, Friday the fourth of December, levels two and three. Starting at UPS room A."),
    ("SUP", "UPS A one is set and levelled. Plinth bolts are torqued, we're waiting on the cable glands for the input side."),
    ("PM", "Fine. When do the glands land?"),
    ("SUP", "Supplier says Monday. It won't hold the schedule, termination isn't until the following week anyway."),
    ("PM", "Good. Battery room A next."),
    ("SUP", "Door's locked, the electrician has the key today. Let's skip it, I'll look in later."),
    ("PM", "Fine. Electrical room on two."),
    ("SUP", "Main switchboard is on its plinth since Wednesday. Riggers brought it up from the store yard. Earth bar is connected."),
    ("PM", "Right. And the cable trays above it?"),
    ("SUP", "Trays are done on this side. The far side is about half. We'll close that out this week."),
    ("PM", "Okay. Data hall one. These are the four CRAH units?"),
    ("SUP", "Yes, two zero one to two zero four, all set on the floor stands. Pipe connections next week."),
    ("PM", "Good. Watch the floor tiles around the stands, I don't want them chipped before handover."),
    ("SUP", "Noted. I'll get the boards down today."),
    ("PM", "Up to level three. UPS room B."),
    ("SUP", "UPS B one, set on Monday. Here's the thing though. Look at the door. When it opens it hits the cabinet corner."),
    ("PM", "Yeah, that's a problem. How much do you need?"),
    ("SUP", "Six hundred mil would do it. Shift the whole unit six hundred millimetres east, toward the battery room wall. There's room, the cable entry is from above."),
    ("PM", "Okay. Move UPS B one six hundred millimetres east to clear the door swing. Approved. Go ahead."),
    ("SUP", "Got it. We'll move it before the glands go in."),
    ("PM", "Battery room B, is anything here yet?"),
    ("SUP", "Not that I've seen. The room's clean, the cable tray is in. Strings are due next week."),
    ("PM", "Okay. Data hall two."),
    ("SUP", "First two CRAH units came in about an hour ago. They're still on skates by the door."),
    ("PM", "And plant room three oh one?"),
    ("SUP", "Chiller one is on the pad since this morning. The crane comes back tomorrow for the rest."),
    ("PM", "Good. That's the walk. Thanks, everyone. Stopping the recording."),
]
VOICE_NOTES = [  # file stem, date-time, language, line (storekeeper, synthetic)
    ("VN_2026-12-05_1140", "2026-12-05 11:40", "hi",
     "Polar Kinetics ki gaadi aayi thi. Ticket pe chaar pump likha hai, lekin sirf teen pump aaye hain. Teeno store bay C mein rakh diye hain."),
    ("VN_2026-12-04_1335", "2026-12-04 13:35", "hi",
     "AeroFlux ke do CRAH unit aaye hain, data hall do mein utaar diye. Baaki do baad mein aayenge, aisa driver bol raha tha."),
    ("VN_2026-11-26_1035", "2026-11-26 10:35", "en",
     "Generator crate for GEN one is in the generator yard. The label on the crate just says GEN 1. Second one is next to it."),
    # Added 6 Dec: they back what the pack already shows; nothing new is planted.
    ("VN_2026-12-06_1010", "2026-12-06 10:10", "hi",
     "Fire pump room mein abhi tak koi pump nahi aaya. Store mein bhi fire pump ka koi crate nahi hai."),               # backs P6
    ("SUP_2026-12-06_1120", "2026-12-06 11:20", "en",
     "Roof check. Chiller three is on its pad and the pipe crew has started on it. The other chiller pad up here is still "
     "empty. Chiller two never came up to the roof."),                                                                   # backs P1
]
VOICE_SPEAKER = {"SUP_2026-12-06_1120": "SUP"}   # every other note is the storekeeper
# Not in the pack: VN_2026-12-02_1615 (Hindi, "riggers moved the Voltaris switchboard from store bay A to the L2
# electrical room"). Its take is kept in assets/voice_takes/, but Whisper small loops on it and returns no usable text.

# Photos a site worker takes on the phone for the two missions (demo only; not part of the evidence pack).
MISSION_PHOTOS = [
    ("2026-12-07 09:10", "PH-07", "B-201", "room", ["BATT-A"]),   # settles the 9-day blind spot
    ("2026-12-07 09:25", "PH-07", "B-301", "bare", []),           # BATT-B's room is empty: vendor claim contradicted
    ("2026-12-07 15:30", "PH-11", "P-301", "units", ["CHWP-1", "CHWP-2"]),   # pumps moved up from store: T-035 no longer stalls
]

# Storyboard A demo (not part of the evidence pack): AeroFlux's second lot arrives early, on 7 Dec.
# The ticket says two AX-150 units; one crate is stencilled AX-120, the model SUB-121-03 rejected.
GATE_TICKET = {"no": "DT-0462", "po": "PO-121", "date": "2026-12-07", "time": "11:25", "vehicle": "MH-43-AF-6620",
               "deliver_to": "DH-301", "lines": [("CRAH-302", "CRAH unit AX-150", 1, "AFX-26-1032"),
                                                 ("CRAH-304", "CRAH unit AX-150", 1, "AFX-26-0941")]}
GATE_CRATES = {"CRAH-302": ("AX-150", "AFX-26-1032"), "CRAH-304": ("AX-120", "AFX-26-0941")}
GATE_PHOTO = ("2026-12-07 11:31", "PH-07", "G-01", "crates", ["CRAH-302", "CRAH-304"])

# More gate deliveries for storyboard A (demo only): ones that should be signed, each tying back to an open problem.
GATE_MORE = [
    {"ticket": {"no": "DT-0465", "po": "PO-118", "date": "2026-12-07", "time": "14:40", "vehicle": "MH-04-PK-3391",
                "deliver_to": "Store bay C", "lines": [("CHWP-4", "Chilled water pump PK-P75", 1, "PK-P-4404")]},
     "photo": ("2026-12-07 14:46", "PH-07", "G-01", "crates", ["CHWP-4"])},          # makes up DT-0457's shortfall (P2)
    {"ticket": {"no": "DT-0466", "po": "PO-111", "date": "2026-12-07", "time": "16:05", "vehicle": "MH-12-KV-4410",
                "deliver_to": "B-301", "lines": [("BATT-B", "Battery string KB-480, 40 cabinets", 1, "KV-B-7711")]},
     "photo": ("2026-12-07 16:12", "PH-07", "G-01", "crates", ["BATT-B"])},          # the string Kavach said came on 28 Nov (P5)
]
