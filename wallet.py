import json
import os
from rsa_crypto import generate_keys, public_key_to_address


def load_wallet(wallet_path):
    if not os.path.exists(wallet_path):
        return {"accounts": {}}
    with open(wallet_path, "r", encoding="utf-8") as file_obj:
        return json.load(file_obj)


def save_wallet(wallet_path, wallet_data):
    with open(wallet_path, "w", encoding="utf-8") as file_obj:
        json.dump(wallet_data, file_obj, indent=2, ensure_ascii=False)


def create_wallet_account(wallet_path, name, bits=512):
    name = name.strip()
    if not name:
        raise ValueError("Account name cannot be empty")
    public_key, private_key = generate_keys(bits=bits)
    address = public_key_to_address(public_key)
    wallet = load_wallet(wallet_path)
    wallet["accounts"][address] = {
        "name": name,
        "public_key": public_key,
        "private_key": private_key,
    }
    save_wallet(wallet_path, wallet)
    return name, address, public_key


def get_private_key(wallet_path, address):
    wallet = load_wallet(wallet_path)
    entry = wallet["accounts"].get(address)
    if not entry:
        return None
    return entry["private_key"]


def get_wallet_accounts(wallet_path):
    return load_wallet(wallet_path)["accounts"]


def short_address(address):
    n_hex = address.split(":")[0]
    if len(n_hex) <= 10:
        return n_hex
    return f"{n_hex[:4]}...{n_hex[-4:]}"


def format_account(address, names=None):
    name = (names or {}).get(address, "Unknown")
    return f"{name} ({short_address(address)})"


def resolve_account_address(query, names):
    query = query.strip()
    if not query:
        return None
    if query in names:
        return query
    matches = [addr for addr, name in names.items() if name.lower() == query.lower()]
    if len(matches) == 1:
        return matches[0]
    prefix_matches = [addr for addr in names if addr.startswith(query)]
    if len(prefix_matches) == 1:
        return prefix_matches[0]
    return None
