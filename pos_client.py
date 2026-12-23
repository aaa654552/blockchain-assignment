# Automatically written code: Antigravity (Gemini) added va_print_view_footer and view footer calls # assistant
import sys
from merkle import merkle_proof, verify_merkle_proof
from pos_blockchain import (
    add_waiting_transaction,
    create_account_with_faucet,
    create_pos_block,
    init_pos_chain,
    load_pos_chain,
    run_pos_experiment,
)
from pos_verify import run_four_attacks, verify_pos_blockchain
from transactions import (
    build_stake_tx,
    build_transfer_tx,
    build_unstake_tx,
    build_utxo_set,
    get_balance,
    tx_to_merkle_leaf,
)
from wallet import (
    format_account,
    get_private_key,
    get_wallet_accounts,
    resolve_account_address,
)

AUTHOR = "Uvazyrov Akylzhan"


def va_print_view_footer():  # assistant
    print("\nView: virtual assistant")  # assistant


def _parse_positive_int(prompt):
    raw = input(prompt).strip()
    try:
        val = int(raw)
        return val
    except ValueError:
        return None


def show_menu(chain_path, wallet_path):
    data = load_pos_chain(chain_path)
    block_count = len(data["blocks"])
    waiting_count = len(data["waiting_transactions"])
    wallet_count = len(get_wallet_accounts(wallet_path))
    print(f"\n===My PoS Blockchain  author: {AUTHOR}   interface: handmade===")
    print(
        f"Chain: {chain_path} (blocks: {block_count}, waiting: {waiting_count})  |  "
        f"Wallet: {wallet_path} (keys: {wallet_count})"
    )
    print("1. Create account (+100 faucet)")
    print("2. Show accounts, balances & account history")
    print("3. Send coins (transfer)")
    print("4. Stake coins")
    print("5. Unstake coins")
    print("6. Show waiting transactions")
    print("7. Create block (Proof of Stake)")
    print("8. Verify blockchain")
    print("9. Block explorer & Merkle proof")
    print("10. Search transaction by ID")
    print("11. Run 100-block PoS experiment")
    print("12. Run 4 attacks verification demo")
    print("0. Exit")
    va_print_view_footer()  # assistant


def handle_create_account(chain_path, wallet_path):
    name = input("New account name: ").strip()
    if not name:
        print("Account name cannot be empty.")
        return
    name, addr, faucet_tx = create_account_with_faucet(chain_path, wallet_path, name)
    data = load_pos_chain(chain_path)
    print(f"Created account: {format_account(addr, data['account_names'])}")
    print(f"Faucet tx queued (+100 coins): {faucet_tx['id']}")
    va_print_view_footer()  # assistant


def show_account_history(data, address):
    names = data.get("account_names", {})
    utxo_set = build_utxo_set(data["blocks"])
    avail, locked = get_balance(utxo_set, address)
    print(f"\nAccount: {format_account(address, names)}   Available: {avail}   Locked: {locked}")
    print(f"{'Block':<7} {'Type':<10} {'From / To':<22} {'Amount':>8}")

    all_outputs = {}
    for block in data["blocks"]:
        for tx in block["transactions"]:
            for idx, out in enumerate(tx["outputs"]):
                all_outputs[(tx["id"], idx)] = out

    for block in data["blocks"]:
        b_idx = block["header"]["index"]
        for tx in block["transactions"]:
            tx_type = tx["type"]
            if tx_type in ("genesis", "faucet", "reward"):
                for out in tx["outputs"]:
                    if out["address"] == address:
                        tag = " (locked)" if out.get("locked") else ""
                        print(f"{b_idx:<7} {tx_type:<10} {'-':<22} {'+' + str(out['amount']) + tag:>8}")
            else:
                sender_addr = None
                if tx["inputs"]:
                    first_in = tx["inputs"][0]
                    prev_out = all_outputs.get((first_in["tx_id"], first_in["output_index"]))
                    if prev_out:
                        sender_addr = prev_out["address"]

                if tx_type == "transfer":
                    if sender_addr == address:
                        for out in tx["outputs"]:
                            if out["address"] != address:
                                peer = names.get(out["address"], out["address"][:8])
                                print(f"{b_idx:<7} {tx_type:<10} {'to ' + peer:<22} {'-' + str(out['amount']):>8}")
                    else:
                        for out in tx["outputs"]:
                            if out["address"] == address:
                                peer = names.get(sender_addr, "unknown") if sender_addr else "-"
                                print(f"{b_idx:<7} {tx_type:<10} {'from ' + peer:<22} {'+' + str(out['amount']):>8}")
                elif tx_type == "stake" and sender_addr == address:
                    staked = sum(out["amount"] for out in tx["outputs"] if out.get("locked"))
                    print(f"{b_idx:<7} {tx_type:<10} {'lock stake':<22} {str(staked):>8}")
                elif tx_type == "unstake" and sender_addr == address:
                    unlocked = sum(out["amount"] for out in tx["outputs"] if not out.get("locked"))
                    print(f"{b_idx:<7} {tx_type:<10} {'unlock stake':<22} {str(unlocked):>8}")
    va_print_view_footer()  # assistant


def handle_show_accounts(chain_path, wallet_path):
    data = load_pos_chain(chain_path)
    names = data.get("account_names", {})
    utxo_set = build_utxo_set(data["blocks"])
    wallet_accs = get_wallet_accounts(wallet_path)

    print("\n--- Accounts ---")
    print(f"{'Account':<28} {'Available':>10} {'Locked':>10} {'In Wallet':>10}")
    for addr in names:
        avail, locked = get_balance(utxo_set, addr)
        in_w = "yes" if addr in wallet_accs else "no"
        print(f"{format_account(addr, names):<28} {avail:>10} {locked:>10} {in_w:>10}")
    va_print_view_footer()  # assistant

    query = input("\nEnter account name to view transactions (or Enter to skip): ").strip()
    if query:
        addr = resolve_account_address(query, names)
        if not addr:
            print("Account not found.")
        else:
            show_account_history(data, addr)


def handle_send_coins(chain_path, wallet_path):
    data = load_pos_chain(chain_path)
    names = data.get("account_names", {})
    sender_q = input("Sender name or address: ").strip()
    sender_addr = resolve_account_address(sender_q, names)
    if not sender_addr:
        print("Rejected: sender account not found.")
        return
    priv_key = get_private_key(wallet_path, sender_addr)
    if priv_key is None:
        print("Rejected: this wallet does not have the private key for that sender.")
        return

    receiver_q = input("Receiver name or address: ").strip()
    receiver_addr = resolve_account_address(receiver_q, names)
    if not receiver_addr:
        print("Rejected: receiver account not found.")
        return

    amount = _parse_positive_int("Amount (whole number): ")
    if amount is None:
        print("Rejected: amount must be a positive whole number.")
        return
    note = input("Note (optional): ").strip()

    utxo_set = build_utxo_set(data["blocks"])
    tx, err = build_transfer_tx(
        sender_addr,
        priv_key,
        receiver_addr,
        amount,
        utxo_set,
        waiting_txs=data["waiting_transactions"],
        note=note,
    )
    if err:
        print(f"Rejected: {err}")
        return
    ok, msg = add_waiting_transaction(chain_path, tx)
    if ok:
        print(f"Transaction accepted and queued. ID: {tx['id']}")
    else:
        print(f"Rejected: {msg}")


def handle_stake(chain_path, wallet_path):
    data = load_pos_chain(chain_path)
    names = data.get("account_names", {})
    sender_q = input("Account name or address to stake from: ").strip()
    sender_addr = resolve_account_address(sender_q, names)
    if not sender_addr:
        print("Rejected: account not found.")
        return
    priv_key = get_private_key(wallet_path, sender_addr)
    if priv_key is None:
        print("Rejected: this wallet does not have the private key for that account.")
        return
    amount = _parse_positive_int("Stake amount (whole number): ")
    if amount is None:
        print("Rejected: amount must be a positive whole number.")
        return
    utxo_set = build_utxo_set(data["blocks"])
    tx, err = build_stake_tx(
        sender_addr,
        priv_key,
        amount,
        utxo_set,
        waiting_txs=data["waiting_transactions"],
    )
    if err:
        print(f"Rejected: {err}")
        return
    ok, msg = add_waiting_transaction(chain_path, tx)
    print(f"Stake queued. ID: {tx['id']}" if ok else f"Rejected: {msg}")


def handle_unstake(chain_path, wallet_path):
    data = load_pos_chain(chain_path)
    names = data.get("account_names", {})
    sender_q = input("Account name or address to unstake from: ").strip()
    sender_addr = resolve_account_address(sender_q, names)
    if not sender_addr:
        print("Rejected: account not found.")
        return
    priv_key = get_private_key(wallet_path, sender_addr)
    if priv_key is None:
        print("Rejected: this wallet does not have the private key for that account.")
        return
    amount = _parse_positive_int("Unstake amount (whole number): ")
    if amount is None:
        print("Rejected: amount must be a positive whole number.")
        return
    utxo_set = build_utxo_set(data["blocks"])
    tx, err = build_unstake_tx(
        sender_addr,
        priv_key,
        amount,
        utxo_set,
        waiting_txs=data["waiting_transactions"],
    )
    if err:
        print(f"Rejected: {err}")
        return
    ok, msg = add_waiting_transaction(chain_path, tx)
    print(f"Unstake queued. ID: {tx['id']}" if ok else f"Rejected: {msg}")


def handle_show_waiting(chain_path):
    data = load_pos_chain(chain_path)
    names = data.get("account_names", {})
    waiting = data["waiting_transactions"]
    if not waiting:
        print("No waiting transactions.")
        va_print_view_footer()  # assistant
        return
    for idx, tx in enumerate(waiting):
        outs = ", ".join(
            f"{format_account(o['address'], names)}: {o['amount']}{' [locked]' if o.get('locked') else ''}"
            for o in tx["outputs"]
        )
        print(f"  [{idx}] {tx['type']} | id={tx['id'][:12]}... | outputs: {outs} | note: {tx.get('note', '')}")
    va_print_view_footer()  # assistant


def handle_block_explorer(chain_path):
    data = load_pos_chain(chain_path)
    names = data.get("account_names", {})
    blocks = data["blocks"]
    print(f"\nTotal blocks: {len(blocks)} (0..{len(blocks) - 1})")
    for b in blocks:
        hdr = b["header"]
        val_str = format_account(hdr["validator"], names)
        print(f"  Block #{hdr['index']} | time={hdr['timestamp']} | validator={val_str} | txs={len(b['transactions'])}")
    va_print_view_footer()  # assistant

    raw = input("Enter block number for details (or Enter to go back): ").strip()
    if not raw:
        return
    try:
        idx = int(raw)
        block = blocks[idx]
    except (ValueError, IndexError):
        print("Invalid block number.")
        return

    hdr = block["header"]
    print(f"\n--- Block #{hdr['index']} ---")
    print(f"Time:          {hdr['timestamp']}")
    print(f"Validator:     {format_account(hdr['validator'], names)}")
    print(f"Prev hash:     {hdr['previous_hash']}")
    print(f"Merkle root:   {hdr['merkle_root']}")
    print(f"Block hash:    {block['hash']}")
    sig = hdr.get("signature", "")
    print(f"Signature:     {sig[:24] + '...' if len(sig) > 24 else (sig or '(none - genesis)')}")
    print("Transactions:")
    for t_idx, tx in enumerate(block["transactions"]):
        outs = ", ".join(
            f"{format_account(o['address'], names)}={o['amount']}{' [locked]' if o.get('locked') else ''}"
            for o in tx["outputs"]
        )
        print(f"  [{t_idx}] {tx['type']} | id={tx['id']} | {outs}")
    va_print_view_footer()  # assistant

    proof_raw = input("Check Merkle proof for tx index (or Enter to skip): ").strip()
    if proof_raw:
        try:
            t_idx = int(proof_raw)
            leaves = [tx_to_merkle_leaf(tx) for tx in block["transactions"]]
            proof = merkle_proof(leaves, t_idx)
            ok = verify_merkle_proof(leaves[t_idx], proof, hdr["merkle_root"])
            print(f"Merkle proof steps: {len(proof)}, valid: {ok}")
        except (ValueError, IndexError):
            print("Invalid transaction index.")


def handle_search_tx(chain_path):
    data = load_pos_chain(chain_path)
    names = data.get("account_names", {})
    query = input("Transaction ID (or prefix): ").strip()
    if not query:
        return

    found = None
    status = None
    block_num = None

    for tx in data["waiting_transactions"]:
        if tx["id"].startswith(query):
            found = tx
            status = "waiting"
            block_num = "-"
            break

    if found is None:
        for block in data["blocks"]:
            for tx in block["transactions"]:
                if tx["id"].startswith(query):
                    found = tx
                    status = "confirmed"
                    block_num = block["header"]["index"]
                    break
            if found:
                break

    if found is None:
        print("Transaction not found.")
        return

    print(f"\nTransaction ID: {found['id']}")
    print(f"Type:           {found['type']}")
    print(f"Status:         {status}")
    print(f"Block number:   {block_num}")
    print(f"Note:           {found.get('note', '')}")
    print("Inputs:")
    if not found["inputs"]:
        print("  (none)")
    else:
        for inp in found["inputs"]:
            print(f"  tx={inp['tx_id'][:16]}... output_index={inp['output_index']}")
    print("Outputs:")
    for idx, out in enumerate(found["outputs"]):
        lock_str = " [locked]" if out.get("locked") else ""
        print(f"  [{idx}] {format_account(out['address'], names)} -> {out['amount']}{lock_str}")
    va_print_view_footer()  # assistant


def handle_experiment():
    raw = input("Number of blocks to simulate (default 100): ").strip()
    num_blocks = int(raw) if raw.isdigit() and int(raw) >= 1 else 100
    print(f"Running PoS experiment for {num_blocks} blocks (stakes: Victor=50, Bob=30, Alice=20)...")
    results = run_pos_experiment(num_blocks=num_blocks)
    print(f"\n{'Validator':<12} {'Stake':>8} {'Stake %':>10} {'Blocks':>8} {'Block %':>10}")
    for row in results:
        print(
            f"{row['name']:<12} {row['stake']:>8} {row['stake_share']:>9.1f}% "
            f"{row['blocks']:>8} {row['block_share']:>9.1f}%"
        )
    va_print_view_footer()  # assistant


def handle_four_attacks(chain_path):
    print("\nRunning 4 attacks on temporary copies of the blockchain file...")
    for label, ok, msg in run_four_attacks(chain_path):
        status = "DETECTED" if not ok else "MISSED"
        print(f"  {label:<22} -> [{status}] {msg}")
    va_print_view_footer()  # assistant


def run_client():
    chain_path = sys.argv[1] if len(sys.argv) > 1 else "pos_chain.json"
    wallet_path = sys.argv[2] if len(sys.argv) > 2 else "wallet.json"

    if load_pos_chain(chain_path) is None:
        val_name = input("New chain! Starting validator name (default Victor): ").strip() or "Victor"
        print("Generating 512-bit RSA keys for starting validator...")
        _, addr = init_pos_chain(chain_path, wallet_path, validator_name=val_name)
        data = load_pos_chain(chain_path)
        print(f"Initialized {chain_path} with starting validator {format_account(addr, data['account_names'])} (50 locked coins).")

    while True:
        show_menu(chain_path, wallet_path)
        choice = input("Choose option: ").strip()
        if choice == "1":
            handle_create_account(chain_path, wallet_path)
        elif choice == "2":
            handle_show_accounts(chain_path, wallet_path)
        elif choice == "3":
            handle_send_coins(chain_path, wallet_path)
        elif choice == "4":
            handle_stake(chain_path, wallet_path)
        elif choice == "5":
            handle_unstake(chain_path, wallet_path)
        elif choice == "6":
            handle_show_waiting(chain_path)
        elif choice == "7":
            ok, msg, _ = create_pos_block(chain_path, wallet_path)
            print(msg)
            va_print_view_footer()  # assistant
        elif choice == "8":
            ok, msg = verify_pos_blockchain(chain_path)
            print(msg)
            va_print_view_footer()  # assistant
        elif choice == "9":
            handle_block_explorer(chain_path)
        elif choice == "10":
            handle_search_tx(chain_path)
        elif choice == "11":
            handle_experiment()
        elif choice == "12":
            handle_four_attacks(chain_path)
        elif choice == "0":
            print("Bye!")
            break
        else:
            print("Unknown option.")


if __name__ == "__main__":
    run_client()
