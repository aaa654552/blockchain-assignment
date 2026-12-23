from datetime import datetime, timezone
from blocks import compute_block_hash, load_chain, save_chain
from merkle import merkle_root

def mine_block(file_path, miner_name):
    data = load_chain(file_path)
    reward = f"reward -> {miner_name}: 50"
    records = [reward] + list(data["waiting_records"])
    block_merkle_root = merkle_root(records)
    last_block = data["blocks"][-1]
    index = len(data["blocks"])
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    nonce = 0

    while True:
        header = {
            "index": index,
            "timestamp": timestamp,
            "previous_hash": last_block["hash"],
            "merkle_root": block_merkle_root,
            "miner": miner_name,
            "nonce": nonce,
        }
        block_hash = compute_block_hash(header)
        if block_hash.startswith("00"):
            break
        nonce += 1
        
    block = {"header": header, "records": records, "hash": block_hash}
    data["blocks"].append(block)
    data["waiting_records"] = []
    save_chain(file_path, data)
    print(f"Mined block #{index}")
    print(f"Records: {len(records)}")
    print(f"Merkle root: {block_merkle_root}")
    print(f"Nonce: {nonce}")
    print(f"Block hash: {block_hash}")
    return block