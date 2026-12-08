"""Maakt fictieve voorbeelddata met dezelfde tabbladen en kolommen als de echte werkmap.
Alle namen, klanten en nummers zijn verzonnen. Echte data wordt nooit gecommit."""
import datetime as dt
import random
from pathlib import Path

import openpyxl

random.seed(7)
OUT = Path(__file__).parent / "sample" / "feedback_sample.xlsx"
KLANTEN = ["Klant Noord", "Klant Zuid", "Klant Oost"]
TYPES = ["APTV", "HDF", "eDF", "LTV", "e-FTV"]
GROEPEN = [("Electronics", "Electrical_24V", "Cables"), ("Mechanical", "Chassis_steel_structure", "Primary structure"),
           ("Hydraulics", "Hydraulic_system", "Leaking"), ("Documentation", "VD Vehicle design spec", "Not up to date"),
           ("Safety", "Other", "Not according ISO standards"), ("Software", "Software machine", "Fault code")]
RESP = ["Production Mechanic", "Engineering Mechanic", "Engineering Software", "Production Electrical", "After sales"]

machines = []
for i in range(8):
    k, t = KLANTEN[i % 3], TYPES[i % 5]
    machines.append((f"{k}/P9{100 + i // 2}-{i % 2 + 1}/{t}/{9000 + i}", f"P9{100 + i // 2}", k, t, 9000 + i))

wb = openpyxl.Workbook()
wb.active.title = "Start"
p = wb.create_sheet("PDatabase")
p.append(["Pname", "Project", "Pquantity", "Phnumber", "Pstatus", "Pphase", "Machine", "Customer", "Serial1", "Serial2", "Buildyear", "FATstatus", "FITstatus"])
for pn, pr, k, t, s in machines:
    p.append([pn, pr, 1, None, "Active", "3.0 Test phase", t, k, s, None, "2026", "To Do", "Released"])

f = wb.create_sheet("FDatabase")
f.append(["Fnumber", "Type", "Number", "AddNo.", "Customer", "Mtype", "Sfault", "Fault", "Maingroup", "Subgroup", "Item", "Responsible", "Description", "Pname", "Tsolution", "Tsdescription", "C.Debnr", "Serial", "Date & Time", "Username", "EPfeedback", "EPcomp", "Epdate", "Epusername"])
for n in range(30):
    pn, pr, k, t, s = machines[n % 8]
    g = GROEPEN[n % len(GROEPEN)]
    f.append([f"F269{n // 5:03d}-{n % 5 + 1}", "F", 269000 + n // 5, n % 5 + 1, k, t + (" " if n % 4 == 0 else ""),
              "Open" if n % 6 == 0 else "Closed", random.choice(["Minor ", "Major", "Minor", None]), *g,
              random.choice(RESP), f"Fictieve FIT-bevinding {n + 1}", pn, None, None, None, s,
              dt.datetime(2026, 3, 1) + dt.timedelta(days=n * 3), "tester", None, None, None, None])

t_ = wb.create_sheet("TDatabase")
t_.append(["Tnumber", "Type", "Number", "AddNo.", "Date open", "Date Complete", "Employee", "Tstatus", "Project nr.", "Serialnr.", "Customer", "Machine type", "Description", "Main Group / Request", "Subgroup", "Ticket Subject", "Deb. Nr", "Hencon Partnr.", "Hen  reference nr.", "Cust.reference/ PO nr.", "Invoice Nr.", "Pname", "Tsolution", "Tsdescription", "PScope", "Plist", "War", "Date & Time", "Username", "Owner"])
STAT = ["Completed", "In progress", "Engineering", "On hold", "Rejected"]
for n in range(25):
    pn, pr, k, t, s = machines[n % 8]
    g = GROEPEN[n % len(GROEPEN)]
    tid = f"T269{n:03d}-1" if n != 24 else "T269003-1"  # bewust één dubbel nummer
    t_.append([tid, "T", 269000 + n, 1, dt.datetime(2026, 1, 5) + dt.timedelta(days=n * 7), None, "servicemedewerker",
               STAT[n % 5], pr, s, k, t, f"Fictief serviceticket {n + 1}\nTweede regel", g[0], g[1], None, None, None, None, None, None,
               pn, None, None, None, None, random.choice(["Yes", "No", None]), None, None,
               "Engineering Mechanic" if n % 4 == 0 else "After sales"])

OUT.parent.mkdir(parents=True, exist_ok=True)
wb.save(OUT)
print(OUT)
