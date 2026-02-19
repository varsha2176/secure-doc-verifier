from ..config import settings


class BlockchainService:

    def __init__(self):
        self.provider = settings.BLOCKCHAIN_PROVIDER
        self.contract_address = settings.CONTRACT_ADDRESS
        self.private_key = settings.DEPLOYER_PRIVATE_KEY
        self._w3 = None
        self._contract = None

        self.contract_abi = [
            {
                "inputs": [{"name": "_documentHash", "type": "string"}],
                "name": "registerDocument",
                "outputs": [],
                "stateMutability": "nonpayable",
                "type": "function"
            },
            {
                "inputs": [{"name": "_documentHash", "type": "string"}],
                "name": "verifyDocument",
                "outputs": [
                    {"name": "exists", "type": "bool"},
                    {"name": "timestamp", "type": "uint256"},
                    {"name": "verifier", "type": "address"}
                ],
                "stateMutability": "view",
                "type": "function"
            }
        ]

    def _get_w3(self):
        """Lazy load Web3"""
        if self._w3 is None:
            try:
                from web3 import Web3
                self._w3 = Web3(Web3.HTTPProvider(self.provider))
            except Exception as e:
                print(f"Web3 init error: {e}")
                return None
        return self._w3

    def is_connected(self) -> bool:
        """Check blockchain connection"""
        try:
            w3 = self._get_w3()
            if w3 is None:
                return False
            return w3.is_connected()
        except Exception:
            return False

    def register_document(self, document_hash: str) -> dict:
        """Register document hash on blockchain"""
        try:
            w3 = self._get_w3()

            if not w3 or not w3.is_connected():
                return {"success": False, "error": "Blockchain not connected"}

            if not self.contract_address:
                # Simulate blockchain logging when contract not deployed
                return {
                    "success": True,
                    "transaction_hash": f"0x{document_hash[:40]}",
                    "block_number": 1,
                    "gas_used": 21000,
                    "simulated": True
                }

            from eth_account import Account

            account = Account.from_key(self.private_key)
            contract = w3.eth.contract(
                address=self.contract_address,
                abi=self.contract_abi
            )

            transaction = contract.functions.registerDocument(
                document_hash
            ).build_transaction({
                'from': account.address,
                'nonce': w3.eth.get_transaction_count(account.address),
                'gas': 200000,
                'gasPrice': w3.eth.gas_price
            })

            signed_txn = w3.eth.account.sign_transaction(
                transaction,
                private_key=self.private_key
            )

            tx_hash = w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

            return {
                "success": True,
                "transaction_hash": tx_hash.hex(),
                "block_number": tx_receipt['blockNumber'],
                "gas_used": tx_receipt['gasUsed']
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def verify_on_blockchain(self, document_hash: str) -> dict:
        """Verify document on blockchain"""
        try:
            w3 = self._get_w3()

            if not w3 or not w3.is_connected():
                return {"success": False, "error": "Blockchain not connected"}

            if not self.contract_address:
                return {
                    "success": False,
                    "error": "Contract not deployed yet"
                }

            contract = w3.eth.contract(
                address=self.contract_address,
                abi=self.contract_abi
            )

            exists, timestamp, verifier = contract.functions.verifyDocument(
                document_hash
            ).call()

            return {
                "success": True,
                "exists": exists,
                "timestamp": timestamp,
                "verifier": verifier
            }

        except Exception as e:
            return {"success": False, "error": str(e)}