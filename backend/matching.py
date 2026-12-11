import re

def words(text):
    return {w for w in re.split(r"\W+", text.lower()) if len(w) > 2}

def match(lost, found):
    """Attribute and keyword comparison. A suggestion, not proof of ownership."""
    if lost["cat"] != found["cat"]:
        return None
    hits = ["Category"]
    for key, label in (("colour", "Colour"), ("brand", "Brand"), ("place", "Location")):
        if lost[key] and lost[key].strip().lower() == found[key].strip().lower():
            hits.append(label)
    if words(lost["name"] + " " + lost["descr"]) & words(found["name"] + " " + found["descr"]):
        hits.append("Description")
    return hits if len(hits) > 2 else None
