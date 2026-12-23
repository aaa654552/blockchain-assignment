import copy
import json
import os
import tempfile
from merkle import merkle_root
from pos_blockchain import (
    BLOCK_REWARD,
    FAUCET_AMOUNT,
    GENESIS_STAKE,
    choose_validator,
    compute_pos_block_hash,
    load_pos_chain,
)
from rsa_crypto import address_to_public_key
from signature import verify
from transactions import (
    apply_transaction_to_utxo,
    compute_tx_id,
    get_stakes,
    tx_to_merkle_leaf,
    validate_transaction,
)


def verify_pos_data(data):
    blocks = data.get("blocks", [])
    if not blocks:
        return False, "Block 0: missing genesis block"

    utxo_set = {}
    starting_validator = None
    faucet_accounts = set()

    for expected_index, block in enumerate(blocks):
        header = block.get("header", {})
        txs = block.get("transactions", [])

        if header.get("index") != expected_index:
            return False, f"Block {expected_index}: wrong block number"

        if expected_index == 0:
            if header.get("previous_hash") != "0" * 64:
                return False, "Block 0: wrong previous block hash"
        else:
            prev_hash = blocks[expected_index - 1]["hash"]
            if header.get("previous_hash") != prev_hash:
                return False, f"Block {expected_index}: wrong previous block hash"

        leaves = [tx_to_merkle_leaf(tx) for tx in txs]
        if merkle_root(leaves) != header.get("merkle_root"):
            return False, f"Block {expected_index}: wrong Merkle root"

        calc_hash = compute_pos_block_hash(header)
        if calc_hash != block.get("hash"):
            return False, f"Block {expected_index}: wrong block hash"

        if expected_index > 0:
            stakes_before = get_stakes(utxo_set)
            if not stakes_before:
                return False, f"Block {expected_index}: no stakes exist before this block"
            expected_validator = choose_validator(
                blocks[expected_index - 1]["hash"],
                expected_index,
                stakes_before,
            )
            actual_validator = header.get("validator")
            if actual_validator != expected_validator:
                return False, f"Block {expected_index}: wrong validator"
            try:
                val_pub = address_to_public_key(actual_validator)
            except ValueError:
                return False, f"Block {expected_index}: invalid validator public key"
            if not verify(block["hash"], header.get("signature", ""), val_pub):
                return False, f"Block {expected_index}: wrong signature"

        reward_count = 0
        if expected_index == 0:
            if len(txs) != 1 or txs[0].get("type") != "genesis":
                return False, "Block 0: genesis block must contain exactly one genesis transaction"
            gtx = txs[0]
            if compute_tx_id(gtx) != gtx.get("id"):
                return False, "Block 0: wrong transaction id"
            if gtx.get("inputs"):
                return False, "Block 0: genesis transaction cannot have inputs"
            outs = gtx.get("outputs", [])
            if len(outs) != 1 or outs[0].get("amount") != GENESIS_STAKE or not outs[0].get("locked"):
                return False, f"Block 0: genesis transaction must give {GENESIS_STAKE} locked coins"
            starting_validator = outs[0]["address"]
            if header.get("validator") != starting_validator:
                return False, "Block 0: header validator does not match genesis transaction"
            apply_transaction_to_utxo(utxo_set, gtx)
            continue

        for tx in txs:
            tx_type = tx.get("type")
            if tx_type == "genesis":
                return False, f"Block {expected_index}: genesis transaction only allowed in block 0"

            if tx_type == "faucet":
                ok, reason = validate_transaction(tx, utxo_set, waiting_txs=[], allow_system=True)
                if not ok:
                    return False, f"Block {expected_index}: {reason}"
                outs = tx["outputs"]
                if len(outs) != 1 or outs[0]["amount"] != FAUCET_AMOUNT or outs[0].get("locked", False):
                    return False, f"Block {expected_index}: faucet must have one unlocked output of {FAUCET_AMOUNT}"
                recipient = outs[0]["address"]
                if recipient == starting_validator:
                    return False, f"Block {expected_index}: starting validator cannot receive faucet coins"
                if recipient in faucet_accounts:
                    return False, f"Block {expected_index}: duplicate faucet for account"
                faucet_accounts.add(recipient)
                apply_transaction_to_utxo(utxo_set, tx)

            elif tx_type == "reward":
                ok, reason = validate_transaction(tx, utxo_set, waiting_txs=[], allow_system=True)
                if not ok:
                    return False, f"Block {expected_index}: {reason}"
                outs = tx["outputs"]
                if len(outs) != 1 or outs[0]["amount"] != BLOCK_REWARD or outs[0].get("locked", False):
                    return False, f"Block {expected_index}: reward must have one unlocked output of {BLOCK_REWARD}"
                if outs[0]["address"] != header["validator"]:
                    return False, f"Block {expected_index}: reward must go to the block validator"
                reward_count += 1
                apply_transaction_to_utxo(utxo_set, tx)

            else:
                ok, reason = validate_transaction(tx, utxo_set, waiting_txs=[], allow_system=False)
                if not ok:
                    return False, f"Block {expected_index}: {reason}"
                apply_transaction_to_utxo(utxo_set, tx)

        if reward_count != 1:
            return False, f"Block {expected_index}: expected exactly one reward transaction, found {reward_count}"

    blocks_after_genesis = len(blocks) - 1
    expected_total = (
        GENESIS_STAKE
        + FAUCET_AMOUNT * len(faucet_accounts)
        + BLOCK_REWARD * blocks_after_genesis
    )
    actual_total = sum(out["amount"] for out in utxo_set.values())
    if actual_total != expected_total:
        return (
            False,
            f"Block {len(blocks) - 1}: total coins mismatch (actual {actual_total}, expected {expected_total})",
        )

    return True, "Blockchain is valid"


def verify_pos_blockchain(chain_path):
    data = load_pos_chain(chain_path)
    if data is None:
        return False, "Block 0: blockchain file not found"
    return verify_pos_data(data)


def run_four_attacks(chain_path):
    original = load_pos_chain(chain_path)
    if original is None or len(original["blocks"]) < 2:
        return [("Error", False, "Need at least 2 blocks in the chain to run the 4 attacks.")]

    results = []
    with tempfile.TemporaryDirectory() as tmp_dir:
        def test_copy(filename, mutated_data):
            copy_path = os.path.join(tmp_dir, filename)
            with open(copy_path, "w", encoding="utf-8") as f:
                json.dump(mutated_data, f, indent=2)
            return verify_pos_blockchain(copy_path)

        a1 = copy.deepcopy(original)
        target_block = a1["blocks"][-1]
        for b in a1["blocks"][1:]:
            for tx in b["transactions"]:
                if tx["type"] == "transfer":
                    target_block = b
                    break
        target_tx = next(
            (tx for tx in target_block["transactions"] if tx["type"] == "transfer"),
            target_block["transactions"][0],
        )
        target_tx["outputs"][0]["amount"] += 999
        ok1, msg1 = test_copy("attack1_changed_amount.json", a1)
        results.append(("1. Changed amount", ok1, msg1))

        a2 = copy.deepcopy(original)
        spent_tx = None
        for b in a2["blocks"][1:]:
            for tx in b["transactions"]:
                if tx["inputs"]:
                    spent_tx = copy.deepcopy(tx)
                    break
            if spent_tx:
                break
        if spent_tx is not None:
            a2["blocks"][-1]["transactions"].insert(0, spent_tx)
        else:
            a2["blocks"][-1]["transactions"].append(copy.deepcopy(a2["blocks"][1]["transactions"][0]))
        ok2, msg2 = test_copy("attack2_double_spend.json", a2)
        results.append(("2. Double spend", ok2, msg2))

        a3 = copy.deepcopy(original)
        forged_tx = None
        for b in a3["blocks"][1:]:
            for tx in b["transactions"]:
                if tx["inputs"]:
                    forged_tx = tx
                    break
            if forged_tx:
                break
        if forged_tx is not None:
            forged_tx["inputs"][0]["signature"] = "deadbeef" * 8
        else:
            a3["blocks"][-1]["header"]["signature"] = "deadbeef" * 8
        ok3, msg3 = test_copy("attack3_forged_signature.json", a3)
        results.append(("3. Forged signature", ok3, msg3))

        a4 = copy.deepcopy(original)
        last_block = a4["blocks"][-1]
        other_addrs = [
            addr for addr in a4.get("account_names", {})
            if addr != last_block["header"]["validator"]
        ]
        wrong_val = other_addrs[0] if other_addrs else "1234abcd:10001"
        last_block["header"]["validator"] = wrong_val
        last_block["hash"] = compute_pos_block_hash(last_block["header"])
        ok4, msg4 = test_copy("attack4_wrong_validator.json", a4)
        results.append(("4. Wrong validator", ok4, msg4))

    return results
