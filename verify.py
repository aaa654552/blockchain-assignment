from blocks import compute_block_hash, load_chain
from merkle import merkle_root

def check_blockchain(file_path):
    data = load_chain(file_path)
    blocks = data["blocks"]

    if not blocks:
        return False, "Block 0: missing genesis block"

    for expected_index, block in enumerate(blocks):
        header = block["header"]

        if header["index"] != expected_index:
            return False, f"Block {expected_index}: wrong block number"

        if expected_index > 0:
            prev_hash = blocks[expected_index - 1]["hash"]
            if header["previous_hash"] != prev_hash:
                return False, f"Block {expected_index}: wrong previous block hash"

        calc_root = merkle_root(block["records"])
        if calc_root != header["merkle_root"]:
            return False, f"Block {expected_index}: wrong Merkle root"

        calc_hash = compute_block_hash(header)
        if calc_hash != block["hash"]:
            return False, f"Block {expected_index}: wrong block hash"

        if expected_index > 0 and not block["hash"].startswith("00"):
            return False, f"Block {expected_index}: hash does not start with 00"
    return True, "Blockchain is valid"