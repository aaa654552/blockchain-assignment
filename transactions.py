from datetime import datetime, timezone
import json
from rsa_crypto import address_to_public_key
from sha256 import sha256
from signature import sign, verify

SYSTEM_TX_TYPES = ("genesis", "faucet", "reward")
USER_TX_TYPES = ("transfer", "stake", "unstake")
ALL_TX_TYPES = SYSTEM_TX_TYPES + USER_TX_TYPES


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _unsigned_body(tx):
    input_refs = [
        {"tx_id": inp["tx_id"], "output_index": inp["output_index"]}
        for inp in tx.get("inputs", [])
    ]
    return {
        "type": tx["type"],
        "inputs": input_refs,
        "outputs": tx["outputs"],
        "note": tx.get("note", ""),
        "timestamp": tx["timestamp"],
    }


def signing_payload(tx):
    return json.dumps(_unsigned_body(tx), sort_keys=True, separators=(",", ":"))


def compute_tx_id(tx):
    return sha256(signing_payload(tx))


def tx_to_merkle_leaf(tx):
    return json.dumps(tx, sort_keys=True, separators=(",", ":"))


def apply_transaction_to_utxo(utxo_set, tx):
    for inp in tx["inputs"]:
        utxo_set.pop((inp["tx_id"], inp["output_index"]), None)
    for out_idx, out in enumerate(tx["outputs"]):
        utxo_set[(tx["id"], out_idx)] = {
            "address": out["address"],
            "amount": out["amount"],
            "locked": bool(out.get("locked", False)),
        }


def build_utxo_set(blocks):
    utxo_set = {}
    for block in blocks:
        for tx in block["transactions"]:
            apply_transaction_to_utxo(utxo_set, tx)
    return utxo_set


def get_balance(utxo_set, address):
    available = 0
    locked = 0
    for out in utxo_set.values():
        if out["address"] == address:
            if out["locked"]:
                locked += out["amount"]
            else:
                available += out["amount"]
    return available, locked


def get_stakes(utxo_set):
    stakes = {}
    for out in utxo_set.values():
        if out["locked"] and out["amount"] > 0:
            addr = out["address"]
            stakes[addr] = stakes.get(addr, 0) + out["amount"]
    return stakes


def total_locked_coins(utxo_set):
    return sum(out["amount"] for out in utxo_set.values() if out["locked"])


def _waiting_spent_keys(waiting_txs):
    spent = set()
    for tx in waiting_txs or []:
        for inp in tx.get("inputs", []):
            spent.add((inp["tx_id"], inp["output_index"]))
    return spent


def _pending_locked_change(waiting_txs, utxo_set):
    delta = 0
    for tx in waiting_txs or []:
        if tx["type"] == "unstake":
            for inp in tx["inputs"]:
                u = utxo_set.get((inp["tx_id"], inp["output_index"]))
                if u and u["locked"]:
                    delta -= u["amount"]
            for out in tx["outputs"]:
                if out.get("locked", False):
                    delta += out["amount"]
        elif tx["type"] == "stake":
            for out in tx["outputs"]:
                if out.get("locked", False):
                    delta += out["amount"]
    return delta


def validate_transaction(tx, utxo_set, waiting_txs=None, allow_system=False, expected_sender=None):
    tx_type = tx.get("type")
    if tx_type not in ALL_TX_TYPES:
        return False, f"unknown transaction type: {tx_type}"
    if compute_tx_id(tx) != tx.get("id"):
        return False, "wrong transaction id"

    outputs = tx.get("outputs", [])
    if not outputs:
        return False, "transaction must have at least one output"

    output_sum = 0
    for out in outputs:
        amt = out.get("amount")
        if isinstance(amt, bool) or not isinstance(amt, int) or amt <= 0:
            return False, "amount must be a positive whole number"
        if not out.get("address"):
            return False, "output receiver address is missing"
        output_sum += amt

    if tx_type in SYSTEM_TX_TYPES:
        if not allow_system:
            return False, f"{tx_type} transactions can only be created by the program"
        if tx.get("inputs"):
            return False, f"{tx_type} transaction cannot have inputs"
        return True, "OK"

    inputs = tx.get("inputs", [])
    if not inputs:
        return False, "transaction must have at least one input"

    waiting_spent = _waiting_spent_keys(waiting_txs)
    seen_in_tx = set()
    payload = signing_payload(tx)
    input_sum = 0
    sender_address = expected_sender

    for inp in inputs:
        key = (inp.get("tx_id"), inp.get("output_index"))

        if key in seen_in_tx or key in waiting_spent:
            return False, "same output is used twice (double spend)"
        seen_in_tx.add(key)

        utxo = utxo_set.get(key)
        if utxo is None:
            return False, "input does not exist or is already spent"

        owner = utxo["address"]
        if sender_address is None:
            sender_address = owner
        elif owner != sender_address:
            return False, "input does not belong to the sender"

        if tx_type in ("transfer", "stake") and utxo["locked"]:
            return False, f"{tx_type} cannot spend a locked output"
        if tx_type == "unstake" and not utxo["locked"]:
            return False, "unstake can only spend locked outputs"

        try:
            pub_key = address_to_public_key(owner)
        except ValueError:
            return False, "invalid sender public key"
        if not verify(payload, inp.get("signature", ""), pub_key):
            return False, "wrong signature"

        input_sum += utxo["amount"]

    if input_sum != output_sum:
        return False, "sum of inputs is not equal to sum of outputs"

    if tx_type == "transfer" and any(out.get("locked", False) for out in outputs):
        return False, "transfer outputs cannot be locked"
    if tx_type == "stake":
        locked_outs = [out for out in outputs if out.get("locked", False)]
        if not locked_outs or any(out["address"] != sender_address for out in locked_outs):
            return False, "stake must lock coins for the sender"
    if tx_type == "unstake":
        locked_out_sum = sum(out["amount"] for out in outputs if out.get("locked", False))
        remaining = (
            total_locked_coins(utxo_set)
            + _pending_locked_change(waiting_txs, utxo_set)
            + (locked_out_sum - input_sum)
        )
        if remaining <= 0:
            return False, "unstake would leave no locked coins in the system"

    return True, "OK"


def create_system_tx(tx_type, receiver_address, amount, locked=False, note=""):
    tx = {
        "type": tx_type,
        "inputs": [],
        "outputs": [{"address": receiver_address, "amount": amount, "locked": locked}],
        "note": note,
        "timestamp": utc_now(),
    }
    tx["id"] = compute_tx_id(tx)
    return tx


def _select_utxos(utxo_set, waiting_txs, address, target_amount, want_locked):
    waiting_spent = _waiting_spent_keys(waiting_txs)
    selected = []
    collected = 0
    for (tx_id, out_idx), out in utxo_set.items():
        if (tx_id, out_idx) in waiting_spent:
            continue
        if out["address"] == address and bool(out["locked"]) == want_locked:
            selected.append((tx_id, out_idx))
            collected += out["amount"]
            if collected >= target_amount:
                break
    return selected, collected


def _make_signed_tx(tx_type, selected, outputs, private_key, note, utxo_set, waiting_txs, sender_address):
    tx = {
        "type": tx_type,
        "inputs": [{"tx_id": tx_id, "output_index": out_idx, "signature": ""} for tx_id, out_idx in selected],
        "outputs": outputs,
        "note": note,
        "timestamp": utc_now(),
    }
    sig = sign(signing_payload(tx), private_key)
    for inp in tx["inputs"]:
        inp["signature"] = sig
    tx["id"] = compute_tx_id(tx)
    ok, reason = validate_transaction(tx, utxo_set, waiting_txs=waiting_txs, expected_sender=sender_address)
    return (tx, None) if ok else (None, reason)


def build_transfer_tx(sender_address, private_key, receiver_address, amount, utxo_set, waiting_txs=None, note=""):
    if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
        return None, "amount must be a positive whole number"
    selected, collected = _select_utxos(utxo_set, waiting_txs, sender_address, amount, want_locked=False)
    if collected < amount:
        return None, f"insufficient available balance (have {collected}, need {amount})"
    outputs = [{"address": receiver_address, "amount": amount, "locked": False}]
    if collected > amount:
        outputs.append({"address": sender_address, "amount": collected - amount, "locked": False})
    return _make_signed_tx("transfer", selected, outputs, private_key, note, utxo_set, waiting_txs, sender_address)


def build_stake_tx(sender_address, private_key, amount, utxo_set, waiting_txs=None, note="stake"):
    if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
        return None, "amount must be a positive whole number"
    selected, collected = _select_utxos(utxo_set, waiting_txs, sender_address, amount, want_locked=False)
    if collected < amount:
        return None, f"insufficient available balance to stake (have {collected}, need {amount})"
    outputs = [{"address": sender_address, "amount": amount, "locked": True}]
    if collected > amount:
        outputs.append({"address": sender_address, "amount": collected - amount, "locked": False})
    return _make_signed_tx("stake", selected, outputs, private_key, note, utxo_set, waiting_txs, sender_address)


def build_unstake_tx(sender_address, private_key, amount, utxo_set, waiting_txs=None, note="unstake"):
    if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
        return None, "amount must be a positive whole number"
    selected, collected = _select_utxos(utxo_set, waiting_txs, sender_address, amount, want_locked=True)
    if collected < amount:
        return None, f"insufficient locked balance to unstake (have {collected}, need {amount})"
    outputs = [{"address": sender_address, "amount": amount, "locked": False}]
    if collected > amount:
        outputs.append({"address": sender_address, "amount": collected - amount, "locked": True})
    return _make_signed_tx("unstake", selected, outputs, private_key, note, utxo_set, waiting_txs, sender_address)
