"""Editions: the public build is Mercury Home. Paid features are not part of it."""
RANK = {"home": 0, "pro": 1, "ultimate": 2}
PERKS = {"home": dict(model="Lite", excursion=1, desks=3)}
NEEDS = {"screen_record": "pro", "sandbox": "pro", "sandbox_offline": "ultimate", "instant_replay": "ultimate"}
def normalize(key): return ""
def pretty(key): return ""
def key_edition(key, path=None): return None
def key_tier(key, path=None): return None
def redeem(key, web=None): return False, "Product keys aren't part of this build."
def check(tier, key, path=None): return False
def tier_of(edition): return "home"
def tier(): return "home"
def perk(name): return PERKS["home"][name]
def has(feature): return feature not in NEEDS
