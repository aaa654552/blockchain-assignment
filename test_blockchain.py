import os
import tempfile
import unittest
from blocks import add_record, load_chain, save_chain
from merkle import merkle_proof, merkle_root, verify_merkle_proof
from mining import mine_block
from sha256 import count_changed_bits, sha256
from verify import check_blockchain

class TestBlockchain(unittest.TestCase):
    def test_hash_vectors(self):
        self.assertEqual(
            sha256(""),
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        )
        self.assertEqual(
            sha256("abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )
        self.assertEqual(sha256(b"abc"), sha256("abc"))
        bits = count_changed_bits(sha256("abc"), sha256("abd"))
        self.assertGreater(bits, 80)

    def test_merkle_tree_and_proof(self):
        self.assertEqual(
            merkle_root(["a", "b"]),
            "62af5c3cb8da3e4f25061e829ebeea5c7513c54949115b1acc225930a90154da",
        )
        self.assertEqual(
            merkle_root(["a", "b", "c"]),
            "0bdf27bf7ec894ca7cadfe491ec1a3ece840f117989e8c5e9bd7086467bf6c38",
        )
        self.assertEqual(merkle_root(["only"]), sha256("only"))
        records = ["a", "b", "c"]
        root = merkle_root(records)
        for idx, rec in enumerate(records):
            proof = merkle_proof(records, idx)
            self.assertTrue(verify_merkle_proof(rec, proof, root))
            self.assertFalse(verify_merkle_proof(rec + "!", proof, root))

    def test_mining_and_verification(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            chain_file = os.path.join(tmp_dir, "chain.json")
            add_record(chain_file, "Alice -> Bob: 30")
            add_record(chain_file, "Bob -> Carol: 10")
            block1 = mine_block(chain_file, "Miner1")
            self.assertTrue(block1["hash"].startswith("00"))
            self.assertEqual(block1["records"][0], "reward -> Miner1: 50")
            self.assertEqual(load_chain(chain_file)["waiting_records"], [])

            block2 = mine_block(chain_file, "Miner2")
            self.assertEqual(len(block2["records"]), 1)

            valid, msg = check_blockchain(chain_file)
            self.assertTrue(valid)
            self.assertIn("Blockchain is valid", msg)

            tampered = load_chain(chain_file)
            tampered["blocks"][1]["records"][1] = "Alice -> Bob: 3000"
            save_chain(chain_file, tampered)
            valid2, msg2 = check_blockchain(chain_file)
            self.assertFalse(valid2)
            self.assertIn("Block 1", msg2)

if __name__ == "__main__":
    unittest.main()