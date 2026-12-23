import json
import os
from merkle import merkle_root
from rsa_crypto import generate_keys, public_key_to_address
from sha256 import sha256
from signature import sign
from transactions import (
    apply_transaction_to_utxo,
    build_utxo_set,
    create_system_tx,
    get_stakes,
    tx_to_merkle_leaf,
    utc_now,
    validate_transaction,
)
from wallet import create_wallet_account, format_account, get_private_key

GENESIS_STAKE = 50
FAUCET_AMOUNT = 100
BLOCK_REWARD = 10


def compute_pos_block_hash(header):
    header_without_sig = {k: v for k, v in header.items() if k != "signature"}
    encoded = json.dumps(header_without_sig, sort_keys=True, separators=(",", ":"))
    return sha256(encoded)


def save_pos_chain(chain_path, data):
    with open(chain_path, "w", encoding="utf-8") as file_obj:
        json.dump(data, file_obj, indent=2, ensure_ascii=False)


def load_pos_chain(chain_path):
    if not os.path.exists(chain_path):
        return None
    with open(chain_path, "r", encoding="utf-8") as file_obj:
        return json.load(file_obj)


def create_pos_genesis_block(validator_address):
    genesis_tx = create_system_tx(
        "genesis",
        validator_address,
        GENESIS_STAKE,
        locked=True,
        note="Genesis validator stake",
    )
    txs = [genesis_tx]
    leaves = [tx_to_merkle_leaf(tx) for tx in txs]
    header = {
        "index": 0,
        "timestamp": utc_now(),
        "previous_hash": "0" * 64,
        "merkle_root": merkle_root(leaves),
        "validator": validator_address,
        "signature": "",
    }
    return {
        "header": header,
        "transactions": txs,
        "hash": compute_pos_block_hash(header),
    }


def init_pos_chain(chain_path, wallet_path, validator_name="Victor", bits=512):
    name, address, _ = create_wallet_account(wallet_path, validator_name, bits=bits)
    genesis_block = create_pos_genesis_block(address)
    data = {
        "blocks": [genesis_block],
        "waiting_transactions": [],
        "account_names": {address: name},
    }
    save_pos_chain(chain_path, data)
    return data, address


def create_account_with_faucet(chain_path, wallet_path, name, bits=512):
    data = load_pos_chain(chain_path)
    if data is None:
        raise RuntimeError("Blockchain file does not exist. Initialize the chain first.")
    name, address, _ = create_wallet_account(wallet_path, name, bits=bits)
    faucet_tx = create_system_tx("faucet", address, FAUCET_AMOUNT, locked=False, note=f"Faucet for {name}")
    data["account_names"][address] = name
    data["waiting_transactions"].append(faucet_tx)
    save_pos_chain(chain_path, data)
    return name, address, faucet_tx


def add_waiting_transaction(chain_path, tx):
    data = load_pos_chain(chain_path)
    utxo_set = build_utxo_set(data["blocks"])
    ok, reason = validate_transaction(
        tx,
        utxo_set,
        waiting_txs=data["waiting_transactions"],
        allow_system=False,
    )
    if not ok:
        return False, reason
    data["waiting_transactions"].append(tx)
    save_pos_chain(chain_path, data)
    return True, "Transaction added to waiting list"


def choose_validator(previous_hash, block_number, stakes):
    total_stake = sum(s for s in stakes.values() if s > 0)
    if total_stake <= 0:
        raise ValueError("Total stake must be positive to choose a validator")
    seed = int(sha256(f"{previous_hash}{block_number}"), 16)
    ticket = seed % total_stake
    running = 0
    for address in sorted(stakes.keys()):
        stake = stakes[address]
        if stake <= 0:
            continue
        running += stake
        if running > ticket:
            return address
    raise RuntimeError("Failed to select validator")


def create_pos_block(chain_path, wallet_path):
    data = load_pos_chain(chain_path)
    blocks = data["blocks"]
    prev_block = blocks[-1]
    next_index = prev_block["header"]["index"] + 1

    utxo_set = build_utxo_set(blocks)
    stakes = get_stakes(utxo_set)
    chosen_validator = choose_validator(prev_block["hash"], next_index, stakes)

    names = data.get("account_names", {})
    priv_key = get_private_key(wallet_path, chosen_validator)
    if priv_key is None:
        who = format_account(chosen_validator, names)
        return False, f"It is {who}'s turn to create block #{next_index}, but this wallet does not have their key.", None

    working_utxo = {k: dict(v) for k, v in utxo_set.items()}
    included_txs = []
    for tx in data["waiting_transactions"]:
        allow_sys = tx["type"] == "faucet"
        ok, _ = validate_transaction(tx, working_utxo, waiting_txs=[], allow_system=allow_sys)
        if ok:
            apply_transaction_to_utxo(working_utxo, tx)
            included_txs.append(tx)

    reward_tx = create_system_tx(
        "reward",
        chosen_validator,
        BLOCK_REWARD,
        locked=False,
        note=f"Block #{next_index} reward",
    )
    included_txs.append(reward_tx)

    leaves = [tx_to_merkle_leaf(tx) for tx in included_txs]
    header = {
        "index": next_index,
        "timestamp": utc_now(),
        "previous_hash": prev_block["hash"],
        "merkle_root": merkle_root(leaves),
        "validator": chosen_validator,
    }
    block_hash = compute_pos_block_hash(header)
    header["signature"] = sign(block_hash, priv_key)

    new_block = {
        "header": header,
        "transactions": included_txs,
        "hash": block_hash,
    }
    blocks.append(new_block)
    data["waiting_transactions"] = []
    save_pos_chain(chain_path, data)
    who = format_account(chosen_validator, names)
    return True, f"Created block #{next_index} by validator {who} ({len(included_txs)} txs)", new_block


def run_pos_experiment(num_blocks=100, stakes_spec=(("Victor", 50), ("Bob", 30), ("Alice", 20)), bits=512):
    validators = {}
    stakes = {}
    counts = {}
    for name, amount in stakes_spec:
        pub, priv = generate_keys(bits=bits)
        addr = public_key_to_address(pub)
        validators[addr] = {"name": name, "priv": priv}
        stakes[addr] = amount
        counts[addr] = 0

    prev_hash = sha256("PoS-experiment-genesis")
    for block_num in range(1, num_blocks + 1):
        chosen = choose_validator(prev_hash, block_num, stakes)
        counts[chosen] += 1
        header = {
            "index": block_num,
            "previous_hash": prev_hash,
            "validator": chosen,
        }
        prev_hash = compute_pos_block_hash(header)

    total_stake = sum(stakes.values())
    results = []
    for addr in sorted(stakes.keys()):
        name = validators[addr]["name"]
        stake = stakes[addr]
        blocks_won = counts[addr]
        stake_share = stake / total_stake * 100
        block_share = blocks_won / num_blocks * 100
        results.append({
            "name": name,
            "address": addr,
            "stake": stake,
            "stake_share": stake_share,
            "blocks": blocks_won,
            "block_share": block_share,
        })
    return results
