"""What can be sold on Akera, and what a seller must write about it.

This is the single list behind the "sell" form, the market filters, the listing page and the checks on the server:
three categories (food, animals, farm materials), the products in each, the units, and the label details:
brand name, standard mark and its ID, package size, ingredients, safety, storage ... The website reads the same list
from GET /api/public/catalog, so the form and the rules can never disagree."""
from datetime import date

from ..common import ApiError, field

UNITS = {  # key: (label in lists, short label after a number, whole numbers only)
    "kg": ("Kilogram (kg)", "kg", False), "tonne": ("Tonne", "t", False), "litre": ("Litre", "L", False),
    "piece": ("Piece", "pcs", True), "head": ("Animal (head)", "animals", True), "bag": ("Bag / sack", "bags", True),
    "box": ("Box / crate", "boxes", True), "bunch": ("Bunch", "bunches", True), "tray": ("Tray", "trays", True),
    "pack": ("Packet", "packs", True), "bottle": ("Bottle", "bottles", True), "jerrycan": ("Jerrycan", "jerrycans", True),
    "hive": ("Hive / colony", "hives", True), "set": ("Set", "sets", True), "metre": ("Metre", "m", False),
}

# key: (label, type, extra).  type: text | long | number | date | bool | select
FIELDS = {
    # the label: the same for every product
    "brand": ("Brand name or alternative label", "text", {"hint": "The name on the package. No brand? Write a name buyers will know, for example 'Alice's beans'."}),
    "standard_approved": ("It carries an approved standard mark", "bool", {}),
    "standard_name": ("Standard mark", "text", {"placeholder": "e.g. RSB S-Mark, RWANDA FDA, organic certificate"}),
    "standard_id": ("ID number of the mark", "text", {"placeholder": "The licence or registration number on the label"}),
    "package_size": ("Quantity in one package or unit", "text", {"placeholder": "e.g. 25 kg bag, 500 ml bottle, tray of 30"}),
    "quality_grade": ("Quality", "text", {"placeholder": "e.g. grade A, sorted, dry, first harvest"}),
    "ingredients": ("Ingredients", "long", {"placeholder": "Everything inside, the biggest first"}),
    "safety": ("Safety with it", "long", {"placeholder": "Allergies, how to handle it, who should not use it"}),
    "storage": ("How to store it", "text", {"placeholder": "e.g. keep cold at 4 °C, keep dry and off the ground"}),
    # food
    "use": ("Use", "select", {"options": [["eatable", "To eat"], ["drinkable", "To drink"], ["other", "Not food (flowers, for example)"]]}),
    "form": ("Form", "select", {"options": [["raw", "Raw"], ["processed", "Processed"], ["perishable", "Perishable (spoils fast)"]]}),
    "variety": ("Variety", "text", {"placeholder": "e.g. Kinigi potatoes, Roma tomatoes"}),
    "harvest_date": ("Harvest or production date", "date", {}),
    "expiry_date": ("Best before / expiry date", "date", {}),
    # animals
    "breed": ("Breed", "text", {"placeholder": "e.g. Ankole, Friesian cross, local"}),
    "sex": ("Sex", "select", {"options": [["female", "Female"], ["male", "Male"], ["mixed", "Both (a group)"]]}),
    "age": ("Age", "text", {"placeholder": "e.g. 2 years, 8 weeks"}),
    "weight_kg": ("Weight of one animal (kg, about)", "number", {"min": 0, "max": 3000}),
    "ear_tag": ("Ear tag or other identification", "text", {}),
    "vaccinations": ("Vaccinations and treatments, with dates", "long", {}),
    "health": ("Health now", "long", {"placeholder": "Sickness, wounds, medicine given in the last weeks"}),
    "production": ("Pregnant, in milk or laying", "text", {"placeholder": "e.g. 5 months pregnant, 12 L a day"}),
    # farm materials
    "condition": ("Condition", "select", {"options": [["new", "New"], ["used", "Used, works well"], ["repair", "Needs repair"]]}),
    "model": ("Model", "text", {}),
    "year_made": ("Year made", "number", {"min": 1950, "max": 2100}),
    "warranty": ("Warranty", "text", {}),
    "composition": ("What it contains (N-P-K, active ingredient)", "text", {"placeholder": "e.g. NPK 17-17-17, cypermethrin 5%"}),
    "registration_no": ("Product registration number", "text", {"hint": "The registration number printed on the label."}),
    "target": ("Used on (crops, pests, animals)", "text", {}),
    "protection": ("Protection needed (gloves, mask, boots)", "text", {}),
    "wait_days": ("Days to wait before harvest, milk or meat", "number", {"min": 0, "max": 365}),
    "germination": ("Germination (%)", "number", {"min": 0, "max": 100}),
}
LABEL = ["brand", "standard_approved", "standard_name", "standard_id", "package_size", "quality_grade"]
_FOOD = ["use", "form", "variety", "harvest_date", "expiry_date", "ingredients", "safety", "storage"]
_ANIMAL = ["breed", "sex", "age", "weight_kg", "production", "ear_tag", "vaccinations", "health", "safety"]
_ANIMAL_LABEL = ["brand", "standard_approved", "standard_name", "standard_id", "quality_grade"]
_TOOL = ["condition", "model", "year_made", "warranty", "safety", "storage"]
_CHEM = ["composition", "registration_no", "expiry_date", "target", "protection", "wait_days", "safety", "storage"]


def _food(label, units, use="eatable", form="raw"):
    return {"category": "food", "label": label, "units": units, "fields": LABEL + _FOOD, "defaults": {"use": use, "form": form}}


def _animal(label, types, units=("head",)):
    return {"category": "animals", "label": label, "units": list(units), "types": types, "fields": _ANIMAL_LABEL + _ANIMAL, "defaults": {}}


def _mat(label, units, fields, defaults=None, **more):
    return {"category": "materials", "label": label, "units": units, "fields": LABEL + fields, "defaults": defaults or {}, **more}


CATEGORIES = {"food": "Food products", "animals": "Animals", "materials": "Farm materials"}
ITEMS = {
    # ---- food products: raw, processed, perishable; to eat or to drink
    "milk": _food("Milk", ["litre", "jerrycan"], "drinkable", "perishable"),
    "dairy": _food("Yoghurt, cheese, butter", ["kg", "litre", "piece", "pack", "bottle"], "eatable", "processed"),
    "vegetables": _food("Vegetables", ["kg", "bag", "box", "bunch", "tonne"], form="perishable"),
    "fruits": _food("Fruits", ["kg", "piece", "box", "bag", "tonne"], form="perishable"),
    "flowers": _food("Flowers", ["bunch", "piece", "box"], "other", "perishable"),
    "grains": _food("Maize, rice, wheat, sorghum", ["kg", "bag", "tonne"]),
    "beans": _food("Beans, peas, soya, groundnuts", ["kg", "bag", "tonne"]),
    "roots": _food("Potatoes, cassava, sweet potatoes", ["kg", "bag", "tonne"]),
    "bananas": _food("Bananas", ["bunch", "kg", "tonne"], form="perishable"),
    "meat": _food("Meat and fish", ["kg", "piece", "box"], form="perishable"),
    "eggs": _food("Eggs", ["tray", "piece", "box"], form="perishable"),
    "honey": _food("Honey", ["kg", "litre", "bottle", "jerrycan"], form="processed"),
    "coffee_tea": _food("Coffee and tea", ["kg", "bag", "pack", "tonne"], "drinkable"),
    "flour": _food("Flour", ["kg", "bag", "pack", "tonne"], form="processed"),
    "oil": _food("Cooking oil", ["litre", "bottle", "jerrycan"], form="processed"),
    "drinks": _food("Juice and other drinks", ["bottle", "litre", "box", "jerrycan"], "drinkable", "processed"),
    "bread": _food("Bread and baked food", ["piece", "pack", "box", "kg"], form="processed"),
    "spices": _food("Spices and herbs", ["kg", "pack", "bunch"]),
    "other_food": _food("Other food product", ["kg", "litre", "piece", "pack", "box", "bag", "bottle", "bunch", "tonne"]),
    # ---- animals and their categories
    "cattle": _animal("Cattle", ["Dairy cow", "Cow", "Heifer", "Bull", "Ox", "Calf", "Herd"]),
    "goats": _animal("Goats", ["Doe (female)", "Buck (male)", "Kid", "Castrated male", "Herd"]),
    "sheep": _animal("Sheep", ["Ewe (female)", "Ram (male)", "Lamb", "Castrated male", "Flock"]),
    "pigs": _animal("Pigs", ["Sow", "Boar", "Gilt", "Piglet", "Fattening pig"]),
    "chickens": _animal("Chickens", ["Layer", "Broiler", "Local chicken", "Cock", "Pullet", "Day-old chick"]),
    "ducks": _animal("Ducks", ["Duck", "Drake", "Duckling"]), "turkeys": _animal("Turkeys", ["Hen", "Tom", "Poult"]),
    "guinea_fowl": _animal("Guinea fowl", ["Adult", "Keet"]), "geese": _animal("Geese", ["Goose", "Gander", "Gosling"]),
    "pigeons": _animal("Pigeons", ["Pair", "Adult", "Squab"]), "quails": _animal("Quails", ["Layer", "Male", "Chick"]),
    "rabbits": _animal("Rabbits", ["Doe (female)", "Buck (male)", "Kit"]), "guinea_pigs": _animal("Guinea pigs", ["Female", "Male", "Young"]),
    "fish": _animal("Live fish", ["Fingerling", "Table size", "Breeding fish"], ("piece", "kg")),
    "bees": _animal("Bees", ["Colony with hive", "Colony without hive", "Queen"], ("hive", "piece")),
    "donkeys": _animal("Donkeys", ["Female", "Male", "Foal"]), "horses": _animal("Horses", ["Mare", "Stallion", "Gelding", "Foal"]),
    "dogs": _animal("Farm and guard dogs", ["Female", "Male", "Puppy"]), "cats": _animal("Cats", ["Female", "Male", "Kitten"]),
    "other_animal": _animal("Other animal", ["Female", "Male", "Young"], ("head", "piece", "kg")),
    # ---- agricultural materials
    "tools": _mat("Hand tools", ["piece", "set", "box"], _TOOL, {"condition": "new"}),
    "machines": _mat("Machines and engines", ["piece", "set"], _TOOL, {"condition": "new"}),
    "irrigation": _mat("Irrigation and water", ["piece", "set", "metre"], _TOOL, {"condition": "new"}),
    "packaging": _mat("Packaging and storage", ["piece", "bag", "box", "set"], _TOOL, {"condition": "new"}),
    "fertilisers": _mat("Fertilisers and lime", ["kg", "bag", "tonne", "litre"], _CHEM, required=["composition"]),
    "manure": _mat("Manure and compost", ["kg", "bag", "tonne"], ["composition", "safety", "storage"]),
    "pesticides": _mat("Insecticides and other pesticides", ["litre", "bottle", "kg", "pack"], _CHEM, licence="agrochemical_licence",
                       required=["composition", "registration_no", "expiry_date", "safety"]),
    "seeds": _mat("Seeds and seedlings", ["kg", "pack", "piece", "bag"], ["variety", "germination", "harvest_date", "expiry_date", "target", "storage"]),
    "feed": _mat("Animal feed", ["kg", "bag", "tonne"], ["ingredients", "target", "harvest_date", "expiry_date", "safety", "storage"], required=["ingredients"]),
    "vet_medicines": _mat("Veterinary medicines", ["bottle", "pack", "piece", "box"], _CHEM, licence="vet_medicine_licence",
                          required=["composition", "registration_no", "expiry_date", "safety"]),
    "other_material": _mat("Other farm material", ["piece", "set", "kg", "litre", "bag", "box", "metre"], _TOOL),
}

LICENCE_LABEL = {"agrochemical_licence": "agrochemical dealer licence", "vet_licence": "veterinary licence", "vet_medicine_licence": "licence to sell veterinary medicines", "agronomy_certificate": "agronomy certificate"}


def public():
    """The same list for the website."""
    return {"categories": CATEGORIES, "units": {k: {"label": v[0], "short": v[1], "whole": v[2]} for k, v in UNITS.items()},
            "fields": {k: {"label": v[0], "type": v[1], **v[2]} for k, v in FIELDS.items()}, "items": ITEMS}


def qty(n, unit):
    """12.0, 'litre' -> '12 L'."""
    return f"{n:g} {UNITS[unit][1]}" if unit in UNITS else f"{n:g}"


def check_quantity(value, unit):
    if UNITS[unit][2] and abs(value - round(value)) > 1e-9:
        raise ApiError(f"{UNITS[unit][0]} is counted in whole numbers", 422)
    return round(float(value), 2)


def read_details(item, data, selling):
    """Read and check the label details for one product. Only the fields that belong to this product are kept."""
    spec, out = ITEMS[item], {}
    data = data if isinstance(data, dict) else {}
    for key in spec["fields"]:
        label, kind, extra = FIELDS[key]
        try:
            if kind == "bool":
                v = field(data, key, "bool", required=False, default=False) or None
            elif kind == "number":
                v = field(data, key, "float", required=False, min=extra.get("min"), max=extra.get("max"))
            elif kind == "select":
                v = field(data, key, required=False, choices=[o[0] for o in extra["options"]])
            else:
                v = field(data, key, required=False, maxlen=600 if kind == "long" else 160)
        except ApiError as e:
            raise ApiError(e.message.replace(f"'{key}'", f"'{label}'"), 422)
        if v is not None and kind == "date":
            try:
                v = date.fromisoformat(v[:10]).isoformat()
            except ValueError:
                raise ApiError(f"'{label}' must be a date", 422)
        if v is not None:
            out[key] = v
    if out.get("standard_approved") and not out.get("standard_id"):
        raise ApiError("You say it carries an approved standard mark. Write the ID number of the mark, or untick the box.", 422)
    if out.get("standard_approved") and not out.get("standard_name"):
        raise ApiError("Write which standard mark it carries, for example RSB S-Mark.", 422)
    today = date.today().isoformat()
    if selling:
        need = list(spec.get("required", ()))
        if out.get("form") == "processed":
            need += ["ingredients", "expiry_date"]
        for key in need:
            if not out.get(key):
                raise ApiError(f"Write '{FIELDS[key][0]}': buyers need it for this kind of product.", 422)
        if out.get("expiry_date") and out["expiry_date"] < today:
            raise ApiError("This product is past its expiry date, so it cannot be sold here.", 422)
        if out.get("harvest_date") and out["harvest_date"] > today and spec["category"] != "food":
            raise ApiError("The production date cannot be in the future.", 422)
    return out


def expired(details):
    return bool(details.get("expiry_date")) and details["expiry_date"] < date.today().isoformat()
