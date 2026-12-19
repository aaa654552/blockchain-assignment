# Assignment 1 draft
## sha256.py

    def count_changed_bits(hash_a, hash_b):
        diff = int(hash_a, 16) ^ int(hash_b, 16)
        changed = 0
        while diff > 0:
            changed += diff & 1
            diff >>= 1
        return changed

    def show_avalanche(first_text, second_text):
        first_hash = sha256(first_text)
        second_hash = sha256(second_text)
        bits_changed = count_changed_bits(first_hash, second_hash)
        print(f"Input 1: {first_text!r} -> {first_hash}")
        print(f"Input 2: {second_text!r} -> {second_hash}")
        print(f"Changed bits: {bits_changed} / 256 ({bits_changed / 256 * 100:.1f}%)")
        return bits_changed

This code checks how much hash changes when input text changes a little. First function compares two hashes and counts how many bits are different. Second function takes two texts, hashes both with sha256, and calls first function. Then it prints both hashes and shows how many bits changed from 256

## merkle.py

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

This function makes one Merkle root hash from all records in block. First it hashes every record using sha256. Then in loop it joins hashes two by two and hashes them again until only one hash is left. If there is odd number of hashes, it copies last hash to make a pair. In the end it returns that last hash

## blocks.py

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

This function makes the first block of blockchain, called genesis block. It puts "Genesis block" in records and fills header with index 0, current time, miner "genesis", and nonce 0. Because there is no block before it, previous_hash is just 64 zeros. Then it counts Merkle root and block hash, and returns the whole block

## mining.py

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

This loop mines a new block by trying different nonce numbers. Every time it makes a header with current nonce and gets block_hash. If hash starts with "00", loop stops because we found good hash. If not, nonce goes up by 1 and loop tries again

## verify.py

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

This function opens blockchain file and checks blocks from start. First it checks if block list is empty, because then genesis block is missing. Next it goes through blocks in loop and checks that block numbers are in right order. For every block after first one, it checks that previous_hash is same as hash of previous block

## client.py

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

This function shows all blocks from blockchain file on screen. First it loads chain data and goes through every block one by one. For each block it prints block info like number, time, miner, hashes, and nonce. Then it prints all records that are saved inside that block