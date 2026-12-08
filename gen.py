"""Synthetic HCM campaign data: a seasonal malaria chemoprevention (SMC) campaign in a made-up country.

Every place, person, phone number and figure is invented. Tables follow the shape of HCM's own tables
(household, individual, household_member, project_beneficiary, project_task, project_task_resource, stock,
side_effect, referral, project_staff) plus PGR complaints raised during the campaign. Times are epoch
milliseconds, as in HCM.

Usage: python3 gen.py OUT_DIR [HOUSEHOLDS]      (deterministic for a given HOUSEHOLDS)
Writes one tab-separated file per table (Postgres COPY text format) into OUT_DIR.
"""
import sys, os, json, uuid, random, datetime as dt

OUT = sys.argv[1]
N_HH = int(sys.argv[2]) if len(sys.argv) > 2 else 42_000
rng = random.Random(20261208)
os.makedirs(OUT, exist_ok=True)
TENANT = "vl"

def uid():
    return str(uuid.UUID(int=rng.getrandbits(128), version=4))

def ms(t):
    return int(t.replace(tzinfo=dt.timezone.utc).timestamp() * 1000)

def esc(v):
    if v is None: return r"\N"
    if isinstance(v, bool): return "t" if v else "f"
    if isinstance(v, (dict, list)): v = json.dumps(v, separators=(",", ":"))
    s = str(v)
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n")

class Table:
    def __init__(self, name):
        self.f = open(os.path.join(OUT, name + ".tsv"), "w", buffering=1 << 20)
        self.n = 0
    def w(self, *row):
        self.f.write("\t".join(esc(v) for v in row) + "\n"); self.n += 1

T = {n: Table(n) for n in """boundary project product_variant facility hcm_user project_staff address household individual
individual_identifier household_member project_beneficiary project_task project_task_resource side_effect referral stock
pgr_service pgr_address truth_duplicate_individual""".split()}

# ---------------------------------------------------------------- geography (all invented)
SYL = "ka ma lo ri ve na to bu de si ra mo ne li ga zu ko fa te wa yo ba di sa nu".split()
def place(rng_, n=2):
    return "".join(rng_.choice(SYL) for _ in range(n)).capitalize()
used = set()
def uplace(n):
    while True:
        p = place(rng, n)
        if p not in used: used.add(p); return p

created_by = uid()
T0 = dt.datetime(2026, 6, 1, 8, 0)
T["boundary"].w(uid(), TENANT, "VL", "Veloria", "COUNTRY", None, ms(T0))
provinces, districts, lgas, villages = [], [], [], []
for p in range(6):
    pc = f"VL_P{p+1}"; T["boundary"].w(uid(), TENANT, pc, uplace(2) + " Province", "PROVINCE", "VL", ms(T0)); provinces.append(pc)
    for d in range(5):
        dc = f"{pc}_D{d+1}"; T["boundary"].w(uid(), TENANT, dc, uplace(3), "DISTRICT", pc, ms(T0)); districts.append(dc)
        for l in range(6):
            lc = f"{dc}_L{l+1}"; T["boundary"].w(uid(), TENANT, lc, uplace(3), "LOCALITY", dc, ms(T0)); lgas.append(lc)
            for v in range(8):
                vc = f"{lc}_V{v+1}"; vn = uplace(3)
                lat = 7.0 + p * 0.9 + d * 0.15 + rng.random() * 0.12
                lon = 3.0 + l * 0.2 + v * 0.02 + rng.random() * 0.05
                T["boundary"].w(uid(), TENANT, vc, vn, "VILLAGE", lc, ms(T0)); villages.append((vc, vn, lc, dc, pc, lat, lon))

# ---------------------------------------------------------------- campaign, products, facilities
CAMP_START = dt.datetime(2026, 7, 1)
CYCLES = [(i + 1, CAMP_START + dt.timedelta(days=28 * i), CAMP_START + dt.timedelta(days=28 * i + 4)) for i in range(4)]
root_proj = uid()
T["project"].w(root_proj, TENANT, "PJ-2026-07-01-000100", "SMC Veloria 2026", "MR-DN", "SMC", "VL", None,
               ms(CAMP_START), ms(CYCLES[-1][2]), {"cycles": len(CYCLES), "doses": 3}, ms(T0))
dproj = {}
for i, dc in enumerate(districts):
    pid = uid(); dproj[dc] = pid
    T["project"].w(pid, TENANT, f"PJ-2026-07-01-{101 + i:06d}", f"SMC 2026 {dc}", "MR-DN", "SMC", dc, root_proj,
                   ms(CAMP_START), ms(CYCLES[-1][2]), {"cycles": len(CYCLES), "doses": 3}, ms(T0))
PV_INF, PV_CHILD = uid(), uid()
T["product_variant"].w(PV_INF, TENANT, "SPAQ-1", "SPAQ 1 (3-11 months)", "SP 250mg + AQ 75mg", "BLISTER", ms(T0))
T["product_variant"].w(PV_CHILD, TENANT, "SPAQ-2", "SPAQ 2 (12-59 months)", "SP 500mg + AQ 150mg", "BLISTER", ms(T0))

fac_of_lga, fac_of_dist, fac_of_prov = {}, {}, {}
for pc in provinces:
    fid = f"F-{pc}-WH"; fac_of_prov[pc] = fid; T["facility"].w(fid, TENANT, f"{pc} Provincial Store", "WAREHOUSE", 500000, pc, ms(T0))
for dc in districts:
    fid = f"F-{dc}-WH"; fac_of_dist[dc] = fid; T["facility"].w(fid, TENANT, f"{dc} District Store", "WAREHOUSE", 100000, dc, ms(T0))
for lc in lgas:
    fid = f"F-{lc}-HF"; fac_of_lga[lc] = fid; T["facility"].w(fid, TENANT, f"{place(rng, 3)} Health Centre", "HEALTH_FACILITY", 20000, lc, ms(T0))

# ---------------------------------------------------------------- people pools
GIVEN_F = "Amina Aisha Fatima Grace Blessing Mercy Joy Esther Ruth Hauwa Zainab Halima Ngozi Chioma Adaeze Funmi Kemi Bisi Yetunde Folake Precious Gift Comfort Patience Hadiza Rukayat Mariam Khadija Sarah Deborah Rebecca Esi Akosua Ama Abena Efua Nana Awa Fanta Mariama".split()
GIVEN_M = "Ibrahim Musa Abdul Sani Yusuf Usman Emeka Chinedu Obinna Tunde Segun Kunle Femi Bayo David Samuel Daniel John Peter Paul Joseph Michael Kofi Kwame Kojo Yaw Kwesi Ousmane Mamadou Moussa Seydou Bakary Lamine Idrissa Aliyu Garba Bello Danjuma Uche".split()
FAMILY = "Adeyemi Okafor Bello Abubakar Mensah Diallo Traore Keita Coulibaly Ibrahim Mohammed Okonkwo Eze Nwosu Adebayo Ogunleye Balogun Yusuf Danladi Sule Lawal Boateng Asante Owusu Osei Ndiaye Sow Ba Camara Toure Kone Sangare Ouedraogo Sawadogo Kabore Agbaje Olawale Akinola Obi Udeh".split()
def mobile():
    return "0" + rng.choice("789") + rng.choice("01") + "".join(rng.choice("0123456789") for _ in range(8))

def misspell(s):
    r = rng.random()
    if len(s) > 4 and r < 0.35:
        i = rng.randrange(1, len(s) - 1); return s[:i] + s[i + 1:]                 # drop a letter
    if len(s) > 4 and r < 0.6:
        i = rng.randrange(1, len(s) - 2); return s[:i] + s[i + 1] + s[i] + s[i + 2:]  # swap two letters
    if r < 0.8:
        return s.upper()
    return s + rng.choice("aeh")

# ---------------------------------------------------------------- staff (registrar-distributors, supervisors, store keepers)
staff_of_village, sup_of_lga = {}, {}
def staff(role, boundary, proj):
    u = uid(); g = rng.choice(GIVEN_F + GIVEN_M); f = rng.choice(FAMILY)
    T["hcm_user"].w(u, TENANT, f"{role[:3].lower()}{T['hcm_user'].n + 1:05d}", f"{g} {f}", mobile(), role, boundary, ms(T0))
    T["project_staff"].w(uid(), TENANT, proj, u, ms(CAMP_START), ms(CYCLES[-1][2]), ms(T0))
    return u
for (vc, vn, lc, dc, pc, lat, lon) in villages:
    staff_of_village[vc] = [staff("DISTRIBUTOR", vc, dproj[dc]) for _ in range(2)]
for lc in lgas:
    dc = lc.rsplit("_", 1)[0]
    sup_of_lga[lc] = staff("FIELD_SUPERVISOR", lc, dproj[dc]); staff("WAREHOUSE_MANAGER", lc, dproj[dc])
for dc in districts:
    staff("WAREHOUSE_MANAGER", dc, dproj[dc]); staff("DISTRICT_SUPERVISOR", dc, dproj[dc])

def audit(user, t):
    m = ms(t); return (user, m, user, m, 1, False, m, m)

# ---------------------------------------------------------------- registration + delivery
STATUSES = [("ADMINISTRATION_SUCCESS", 0.86), ("BENEFICIARY_ABSENT", 0.05), ("BENEFICIARY_REFUSED", 0.03),
            ("CLOSED_HOUSEHOLD", 0.025), ("BENEFICIARY_INELIGIBLE", 0.015), ("BENEFICIARY_REFERRED", 0.01),
            ("ADMINISTRATION_FAILED", 0.01)]
def pick(choices):
    x = rng.random(); acc = 0
    for v, p in choices:
        acc += p
        if x < acc: return v
    return choices[-1][0]
NOT_DELIVERED = {"BENEFICIARY_ABSENT": "Child not at home", "BENEFICIARY_REFUSED": "Caregiver refused",
                 "CLOSED_HOUSEHOLD": "House closed", "BENEFICIARY_INELIGIBLE": "Child sick, not eligible",
                 "BENEFICIARY_REFERRED": "Referred to facility", "ADMINISTRATION_FAILED": "Child vomited the dose"}
SYMPTOMS = ["VOMITING", "FEVER", "DIARRHOEA", "SKIN_RASH", "ABDOMINAL_PAIN", "DIZZINESS"]

hh_per_village = N_HH / len(villages)
dup_budget = []          # (original individual row values) re-registered later as a near duplicate
delivered = {}           # (village, cycle) -> blisters given, for stock
iid_seq = 0
for (vc, vn, lc, dc, pc, vlat, vlon) in villages:
    proj = dproj[dc]
    n = max(5, int(rng.gauss(hh_per_village, hh_per_village * 0.25)))
    for h in range(n):
        reg_cycle = 1 if rng.random() < 0.82 else rng.choice([2, 3, 4])
        c0 = CYCLES[reg_cycle - 1]
        user = rng.choice(staff_of_village[vc])
        t_reg = c0[1] + dt.timedelta(days=rng.randrange(0, 5), hours=rng.randrange(0, 9), minutes=rng.randrange(60))
        aid = uid(); lat = vlat + rng.gauss(0, 0.01); lon = vlon + rng.gauss(0, 0.01)
        T["address"].w(aid, TENANT, uid(), str(rng.randrange(1, 400)), round(lat, 6), round(lon, 6), round(rng.uniform(3, 40), 1),
                       "RESIDENTIAL", f"{rng.choice(['Off', 'Behind', 'Near'])} {place(rng, 2)} {rng.choice(['Mosque', 'Church', 'Market', 'School', 'Well'])}",
                       vn, vc, *audit(user, t_reg))
        hid, hcr = uid(), uid()
        fam = rng.choice(FAMILY)
        # members: caregiver(s), children under 5, older children, other adults
        members = [("F", rng.randrange(18, 45) * 365 + rng.randrange(365))]
        if rng.random() < 0.7: members.append(("M", rng.randrange(22, 60) * 365 + rng.randrange(365)))
        for _ in range(max(0, int(rng.gauss(1.3, 0.9)))): members.append((rng.choice("MF"), rng.randrange(91, 1825)))
        for _ in range(max(0, int(rng.gauss(1.4, 1.1)))): members.append((rng.choice("MF"), rng.randrange(5, 17) * 365 + rng.randrange(365)))
        if rng.random() < 0.25: members.append((rng.choice("MF"), rng.randrange(50, 80) * 365))
        T["household"].w(hid, TENANT, hcr, len(members), aid, "FAMILY",
                         {"pregnantWomen": int(rng.random() < 0.08), "children": sum(1 for g, a in members if a < 1825)}, *audit(user, t_reg))
        for k, (g, age_days) in enumerate(members):
            iid_seq += 1
            ind, icr = uid(), uid()
            given = rng.choice(GIVEN_F if g == "F" else GIVEN_M)
            dob = (t_reg.date() - dt.timedelta(days=age_days))
            dob_est = age_days >= 1825 and rng.random() < 0.6
            if dob_est: dob = dob.replace(month=1, day=1)
            phone = mobile() if (k == 0 or (age_days > 6570 and rng.random() < 0.5)) else None
            ext_id = f"VLNIN{rng.randrange(10**9, 10**10)}" if age_days > 6570 and rng.random() < 0.35 else None
            row = (ind, f"IND-2026-{iid_seq:08d}", icr, TENANT, given, fam, None, dob.isoformat(), "FEMALE" if g == "F" else "MALE",
                   phone, None, None, aid, {"dobEstimated": dob_est})
            T["individual"].w(*row, *audit(user, t_reg))
            if ext_id: T["individual_identifier"].w(uid(), TENANT, ind, icr, "NATIONAL_ID", ext_id, *audit(user, t_reg))
            T["household_member"].w(uid(), TENANT, hid, hcr, ind, icr, k == 0, uid(), *audit(user, t_reg))
            if rng.random() < 0.012: dup_budget.append((row, ext_id, vc, vn, user, aid, dc, t_reg))
            if not (91 <= age_days < 1825): continue
            # SMC beneficiary
            pb, pbcr = uid(), uid()
            T["project_beneficiary"].w(pb, TENANT, proj, ind, icr, ms(t_reg), pbcr, None, *audit(user, t_reg))
            for (cyc, cs, ce) in CYCLES:
                if cyc < reg_cycle: continue
                if rng.random() < 0.04 + 0.02 * cyc: continue           # missed the visit entirely
                age_now = age_days + (cs - c0[1]).days
                if age_now >= 1825: continue
                st = pick(STATUSES)
                tu = rng.choice(staff_of_village[vc])
                tt = (t_reg if cyc == reg_cycle else cs + dt.timedelta(days=rng.randrange(0, 5), hours=rng.randrange(0, 9))) + dt.timedelta(minutes=rng.randrange(5, 40))
                tid, tcr = uid(), uid()
                T["project_task"].w(tid, TENANT, tcr, proj, pb, pbcr, ms(cs), ms(ce), ms(tt), ms(tt), aid, st,
                                    {"cycleIndex": f"{cyc:02d}", "doseIndex": "01", "deliveryStrategy": "DIRECT",
                                     "ageInMonths": age_now // 30, "lat": round(lat + rng.gauss(0, 0.0005), 6), "lng": round(lon + rng.gauss(0, 0.0005), 6)},
                                    *audit(tu, tt))
                pv = PV_INF if age_now < 365 else PV_CHILD
                ok = st == "ADMINISTRATION_SUCCESS"
                T["project_task_resource"].w(uid(), TENANT, uid(), tid, pv, 1 if ok else 0, ok, None if ok else NOT_DELIVERED[st],
                                             None if ok else "", *audit(tu, tt))
                if ok: delivered[(vc, cyc)] = delivered.get((vc, cyc), 0) + 1
                if ok and rng.random() < 0.012:
                    syms = rng.sample(SYMPTOMS, rng.randrange(1, 3)); st_t = tt + dt.timedelta(days=rng.randrange(0, 3))
                    T["side_effect"].w(uid(), TENANT, uid(), tid, tcr, len(syms), syms, *audit(tu, st_t))
                if st == "BENEFICIARY_REFERRED" or (ok and rng.random() < 0.002):
                    T["referral"].w(uid(), TENANT, uid(), proj, pb, pbcr, tu, "DISTRIBUTOR", fac_of_lga[lc], "HEALTH_FACILITY",
                                    rng.choice(["FEVER", "SICK", "SIDE_EFFECT", "SEVERE_MALNUTRITION"]), *audit(tu, tt))

    # near-duplicate re-registrations of people already registered in this village (dedupe ground truth)
    for (row, ext_id, vc_, vn_, user, aid, dc_, t_reg) in dup_budget:
        iid_seq += 1
        ind, icr = uid(), uid()
        given, fam = row[4], row[5]
        changes = []
        if rng.random() < 0.6: given = misspell(given); changes.append("given_name")
        if rng.random() < 0.4: fam = misspell(fam); changes.append("family_name")
        dob = row[7]
        if rng.random() < 0.4:
            d = dt.date.fromisoformat(dob) + dt.timedelta(days=rng.choice([-365, -30, -1, 1, 30, 365, rng.randrange(-200, 200)]))
            dob = d.isoformat(); changes.append("date_of_birth")
        phone = row[9]
        if phone and rng.random() < 0.3: phone = mobile(); changes.append("mobile_number")
        t2 = t_reg + dt.timedelta(days=rng.choice([0, 1, 28, 56, 84]), hours=rng.randrange(1, 6))
        user2 = rng.choice(staff_of_village[vc_])
        T["individual"].w(ind, f"IND-2026-{iid_seq:08d}", icr, TENANT, given, fam, None, dob, row[8], phone, None, None,
                          aid if rng.random() < 0.5 else None, row[13], *audit(user2, t2))
        if ext_id and rng.random() < 0.5:
            T["individual_identifier"].w(uid(), TENANT, ind, icr, "NATIONAL_ID", ext_id, *audit(user2, t2)); changes.append("same_national_id")
        T["truth_duplicate_individual"].w(ind, row[0], ",".join(changes) or "exact_copy")
    dup_budget = []

# ---------------------------------------------------------------- stock: province -> district -> health facility, issues to distributors, returns
def stock(fac, pv, qty, ttype, reason, party, ptype, sender, stype, receiver, rtype, t, user):
    T["stock"].w(uid(), TENANT, uid(), fac, pv, qty, None, None, ttype, reason, party, ptype,
                 f"WB-{rng.randrange(10**7, 10**8)}", sender, stype, receiver, rtype, ms(t), *audit(user, t))
store_keeper = "system"
for (cyc, cs, ce) in CYCLES:
    pre = cs - dt.timedelta(days=10)
    by_lga = {}
    for (vc, vn, lc, dc, pc, la, lo) in villages:
        by_lga[lc] = by_lga.get(lc, 0) + delivered.get((vc, cyc), 0)
    by_dist, by_prov = {}, {}
    for lc, q in by_lga.items():
        dc = lc.rsplit("_", 1)[0]; by_dist[dc] = by_dist.get(dc, 0) + q
    for dc, q in by_dist.items():
        pc = dc.rsplit("_", 1)[0]; by_prov[pc] = by_prov.get(pc, 0) + q
    for pv, share in ((PV_INF, 0.2), (PV_CHILD, 0.8)):
        for pc, q in by_prov.items():
            qq = int(q * share * 1.15)
            stock(fac_of_prov[pc], pv, qq, "RECEIVED", "RECEIVED", "NATIONAL_STORE", "WAREHOUSE", "NATIONAL_STORE", "WAREHOUSE", fac_of_prov[pc], "WAREHOUSE", pre - dt.timedelta(days=5), store_keeper)
        for dc, q in by_dist.items():
            pc = dc.rsplit("_", 1)[0]; qq = int(q * share * 1.1); t = pre - dt.timedelta(days=2)
            stock(fac_of_prov[pc], pv, qq, "DISPATCHED", "RECEIVED", fac_of_dist[dc], "WAREHOUSE", fac_of_prov[pc], "WAREHOUSE", fac_of_dist[dc], "WAREHOUSE", t, store_keeper)
            stock(fac_of_dist[dc], pv, qq - (rng.randrange(0, 20) if rng.random() < 0.1 else 0), "RECEIVED", "RECEIVED", fac_of_prov[pc], "WAREHOUSE", fac_of_prov[pc], "WAREHOUSE", fac_of_dist[dc], "WAREHOUSE", t + dt.timedelta(days=1), store_keeper)
        for lc, q in by_lga.items():
            dc = lc.rsplit("_", 1)[0]; qq = int(q * share * 1.05) + 10; t = pre + dt.timedelta(days=3)
            stock(fac_of_dist[dc], pv, qq, "DISPATCHED", "RECEIVED", fac_of_lga[lc], "WAREHOUSE", fac_of_dist[dc], "WAREHOUSE", fac_of_lga[lc], "WAREHOUSE", t, store_keeper)
            stock(fac_of_lga[lc], pv, qq, "RECEIVED", "RECEIVED", fac_of_dist[dc], "WAREHOUSE", fac_of_dist[dc], "WAREHOUSE", fac_of_lga[lc], "WAREHOUSE", t + dt.timedelta(days=1), store_keeper)
        for (vc, vn, lc, dc, pc, la, lo) in villages:
            q = int(delivered.get((vc, cyc), 0) * share)
            for d in range(5):
                for u in staff_of_village[vc]:
                    t = cs + dt.timedelta(days=d, hours=7)
                    out = int(q / 10 * rng.uniform(1.0, 1.3)) + 2
                    back = max(0, out - int(q / 10 * rng.uniform(0.9, 1.05)))
                    stock(fac_of_lga[lc], pv, out, "DISPATCHED", "RECEIVED", u, "STAFF", fac_of_lga[lc], "WAREHOUSE", u, "STAFF", t, u)
                    if d == 4 and back:   # leftovers come back at the end of the cycle
                        stock(fac_of_lga[lc], pv, back * 3, "RECEIVED", "RETURNED", u, "STAFF", u, "STAFF", fac_of_lga[lc], "WAREHOUSE", t + dt.timedelta(hours=10), u)
                    if rng.random() < 0.01:
                        stock(fac_of_lga[lc], pv, rng.randrange(1, 6), "DISPATCHED", rng.choice(["LOST_IN_TRANSIT", "DAMAGED_IN_STORAGE", "EXPIRED"]), u, "STAFF", fac_of_lga[lc], "WAREHOUSE", None, None, t + dt.timedelta(hours=11), u)

# ---------------------------------------------------------------- complaints (PGR) raised during the campaign
COMPLAINTS = [("SyncNotWorking", "App will not sync, records stuck on phone"), ("NotEnoughStock", "Ran out of SPAQ before end of day"),
              ("BeneficiaryRefused", "Community leader asked households to refuse"), ("SideEffectReported", "Child vomited after dose, mother worried"),
              ("PaymentNotReceived", "Distributor has not received daily allowance"), ("AppCrash", "App closes when opening the delivery screen"),
              ("WrongBoundary", "Village missing from the boundary list"), ("LoginIssue", "Cannot log in after password change"),
              ("SupervisorAbsent", "No supervisor visited our team this cycle"), ("DrugQuality", "Blisters damaged or tablets crumbled")]
WEIGHTS = [18, 14, 6, 8, 20, 9, 5, 7, 4, 3]
N_PGR = max(200, N_HH // 12)
for i in range(N_PGR):
    (vc, vn, lc, dc, pc, la, lo) = rng.choice(villages)
    code, desc = rng.choices(COMPLAINTS, WEIGHTS)[0]
    cyc, cs, ce = rng.choice(CYCLES)
    t = cs + dt.timedelta(days=rng.randrange(0, 9), hours=rng.randrange(7, 20), minutes=rng.randrange(60))
    status = rng.choices(["RESOLVED", "CLOSEDAFTERRESOLUTION", "PENDINGASSIGNMENT", "PENDINGATLME", "REJECTED", "CANCELLED"], [40, 25, 10, 12, 8, 5])[0]
    by = rng.choice(staff_of_village[vc])
    closed = status in ("RESOLVED", "CLOSEDAFTERRESOLUTION", "REJECTED", "CANCELLED")
    t_end = t + dt.timedelta(hours=rng.expovariate(1 / 40)) if closed else t
    sid = uid()
    T["pgr_service"].w(sid, TENANT, code, f"PGR-2026-{cs:%m-%d}-{i + 1:06d}", desc + rng.choice(["", ".", " - please help", " (urgent)"]),
                       by, {"supervisorName": None, "cycle": cyc, "district": dc}, status,
                       rng.choice([None, 1, 2, 3, 4, 5]) if status == "CLOSEDAFTERRESOLUTION" else None,
                       rng.choice(["mobile", "web", "call-centre"]), by, ms(t), sup_of_lga[lc] if closed else by, ms(t_end))
    T["pgr_address"].w(uid(), TENANT, sid, vn, vc, lc, dc, pc, "VL", round(la, 6), round(lo, 6), by, ms(t))

for name, t in T.items():
    t.f.close(); print(f"{name:30s}{t.n:>12,d}", file=sys.stderr)
