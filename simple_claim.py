from web3 import Web3
import json
import os

# Connect to Avalanche Fuji Testnet
w3 = Web3(Web3.HTTPProvider('https://api.avax-test.network/ext/bc/C/rpc'))

# Contract details
contract_address = '0x85ac2e065d4526FBeE6a2253389669a12318A412'

# Load ABI
with open('NFT.abi', 'r') as f:
    contract_abi = json.load(f)

# Create contract instance
contract = w3.eth.contract(address=contract_address, abi=contract_abi)

# Load private key
with open('EAS5830-Bridge/secret_key.txt', 'r') as f:
    private_key = f.read().strip()

# Get account
account = w3.eth.account.from_key(private_key)
address = account.address

print(f"Address: {address}")
print(f"Balance: {w3.from_wei(w3.eth.get_balance(address), 'ether')} AVAX")

# Simple strategy: Just claim with random nonces until we get one
print("\n🎲 Attempting to claim an NFT with random nonce...")

max_attempts = 10
for attempt in range(max_attempts):
    try:
        # Generate random nonce
        nonce_value = os.urandom(32)
        
        print(f"\nAttempt {attempt + 1}/{max_attempts}")
        print(f"Nonce: {nonce_value.hex()}")
        
        # Get transaction nonce
        tx_nonce = w3.eth.get_transaction_count(address)
        
        # Build transaction
        tx = contract.functions.claim(
            address,
            nonce_value
        ).build_transaction({
            'from': address,
            'nonce': tx_nonce,
            'gas': 250000,
            'gasPrice': w3.eth.gas_price,
            'chainId': 43113
        })
        
        # Sign and send
        signed_tx = w3.eth.account.sign_transaction(tx, private_key)
        tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
        
        print(f"TX: {tx_hash.hex()}")
        
        # Wait for receipt
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=60)
        
        if receipt['status'] == 1:
            print("✅ SUCCESS! NFT claimed!")
            
            # Get the token ID from events
            logs = contract.events.Claim().process_receipt(receipt)
            if logs:
                token_id = logs[0]['args']['tokenId']
                print(f"🎉 Token ID: {token_id}")
            
            # Verify
            balance = contract.functions.balanceOf(address).call()
            print(f"\nTotal NFTs owned: {balance}")
            for i in range(balance):
                tid = contract.functions.tokenOfOwnerByIndex(address, i).call()
                print(f"  - Token ID: {tid}")
            
            print(f"\nView on Snowtrace: https://testnet.snowtrace.io/tx/{tx_hash.hex()}")
            break
        else:
            print("❌ Transaction failed (token already claimed)")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        if "already claimed" in str(e).lower() or "revert" in str(e).lower():
            print("Token was already claimed, trying another...")
            continue
        else:
            break
else:
    print(f"\n⚠️ Couldn't claim after {max_attempts} attempts. The token IDs from random nonces were all taken.")
    print("You may need to try more attempts or use the combine/repossess functions.")

# Final check
print("\n" + "="*60)
final_balance = contract.functions.balanceOf(address).call()
print(f"Final NFT count: {final_balance}")
if final_balance > 0:
    print("✅ You own NFT(s)! The assignment should pass now.")
else:
    print("⚠️ Still no NFTs. Need to try different strategy.")
