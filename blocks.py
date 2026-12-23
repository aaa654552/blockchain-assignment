from datetime import datetime, timezone
import json
import os
from merkle import merkle_root
from sha256 import sha256

def compute_block_hash(header):
    header_json = json.dumps(header, sort_keys=True, separators=(",", ":"))
    return sha256(header_json)

def create_genesis_block():
    records = ["Genesis block"]
    header = {
        "index": 0,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "previous_hash": "0" * 64,
        "merkle_root": merkle_root(records),
        "miner": "genesis",
        "nonce": 0,
    }
    return {
        "header": header,
        "records": records,
        "hash": compute_block_hash(header),
    }

def save_chain(file_path, data):
    with open(file_path, "w", encoding="utf-8") as file_obj:
        json.dump(data, file_obj, indent=2, ensure_ascii=False)

def load_chain(file_path):
    if not os.path.exists(file_path):
        initial_data = {
            "blocks": [create_genesis_block()],
            "waiting_records": [],
        }
        save_chain(file_path, initial_data)
        return initial_data
    with open(file_path, "r", encoding="utf-8") as file_obj:
        return json.load(file_obj)

def add_record(file_path, record_text):
    data = load_chain(file_path)
    data["waiting_records"].append(record_text)
    save_chain(file_path, data)
    return data