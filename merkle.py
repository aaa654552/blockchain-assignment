from sha256 import sha256

def merkle_root(records):
    if not records:
        return ""
    level = [sha256(record) for record in records]
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        next_level = []
        for index in range(0, len(level), 2):
            combined = level[index] + level[index + 1]
            next_level.append(sha256(combined))
        level = next_level
    return level[0]

def merkle_proof(records, target_index):
    if target_index < 0 or target_index >= len(records):
        raise IndexError("Record index out of range")
    level = [sha256(record) for record in records]
    proof = []
    index = target_index
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        if index % 2 == 0:
            proof.append({"side": "right", "hash": level[index + 1]})
        else:
            proof.append({"side": "left", "hash": level[index - 1]})
        next_level = []
        for pair_index in range(0, len(level), 2):
            combined = level[pair_index] + level[pair_index + 1]
            next_level.append(sha256(combined))
        level = next_level
        index //= 2
    return proof

def verify_merkle_proof(record, proof, expected_root):
    current_hash = sha256(record)
    for step in proof:
        if step["side"] == "left":
            current_hash = sha256(step["hash"] + current_hash)
        else:
            current_hash = sha256(current_hash + step["hash"])
    return current_hash == expected_root