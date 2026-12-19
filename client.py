import sys
from blocks import add_record, load_chain
from merkle import merkle_proof, verify_merkle_proof
from mining import mine_block
from verify import check_blockchain
AUTHOR = "Uvazyrov Akylzhan"

def show_menu(miner, file_path):
    data = load_chain(file_path)
    count = len(data["blocks"])
    print(f"\n==My Blockchain==")
    print(f"\nInterface: handmade \nAuthor: {AUTHOR}")
    print(f"Miner: {miner:<15}  file: {file_path:<14}  blocks: {count}")
    print("1. Add a record")
    print("2. Show waiting records")
    print("3. Mine")
    print("4. Verify")
    print("5. Show blocks and block details")
    print("6. Check a record with a Merkle proof")
    print("0. Exit")

def handle_add_record(file_path):
    text = input("Enter record (e.g. Alice -> Bob: 30): ").strip()
    if not text:
        print("Empty record ignored.")
        return
    add_record(file_path, text)
    print("Record added to waiting list.")

def show_waiting(file_path):
    data = load_chain(file_path)
    waiting = data["waiting_records"]
    if not waiting:
        print("No waiting records.")
        return
    for idx, rec in enumerate(waiting):
        print(f"  [{idx}] {rec}")

def show_blocks(file_path):
    data = load_chain(file_path)
    for block in data["blocks"]:
        hdr = block["header"]
        print(f"\n---Block #{hdr['index']}---")
        print(f"Time:          {hdr['timestamp']}")
        print(f"Miner:         {hdr['miner']}")
        print(f"Prev hash:     {hdr['previous_hash']}")
        print(f"Merkle root:   {hdr['merkle_root']}")
        print(f"Nonce:         {hdr['nonce']}")
        print(f"Block hash:    {block['hash']}")
        print("Records:")
        for r_idx, rec in enumerate(block["records"]):
            print(f"  [{r_idx}] {rec}")

def check_merkle_proof(file_path):
    data = load_chain(file_path)
    try:
        block_idx = int(input("Block number: ").strip())
        block = data["blocks"][block_idx]
    except (ValueError, IndexError):
        print("Invalid block number.")
        return
    for r_idx, rec in enumerate(block["records"]):
        print(f"  [{r_idx}] {rec}")
    try:
        rec_idx = int(input("Record index: ").strip())
        record = block["records"][rec_idx]
    except (ValueError, IndexError):
        print("Invalid record index.")
        return
    proof = merkle_proof(block["records"], rec_idx)
    root = block["header"]["merkle_root"]
    ok = verify_merkle_proof(record, proof, root)
    print(f"Record: {record}")
    print("Merkle proof steps:")
    for step in proof:
        print(f"  side={step['side']}, hash={step['hash']}")
    print(f"Expected Merkle root: {root}")
    print(f"Proof valid: {ok}")

def run_client():
    miner = sys.argv[1] if len(sys.argv) > 1 else input("Miner name: ").strip()
    file_path = sys.argv[2] if len(sys.argv) > 2 else "chain.json"
    load_chain(file_path)

    while True:
        show_menu(miner, file_path)
        choice = input("Choose option: ").strip()
        if choice == "1":
            handle_add_record(file_path)
        elif choice == "2":
            show_waiting(file_path)
        elif choice == "3":
            mine_block(file_path, miner)
        elif choice == "4":
            ok, msg = check_blockchain(file_path)
            print(msg)
        elif choice == "5":
            show_blocks(file_path)
        elif choice == "6":
            check_merkle_proof(file_path)
        elif choice == "0":
            print("Bye!")
            break
        else:
            print("Unknown option.")

if __name__ == "__main__":
    run_client()