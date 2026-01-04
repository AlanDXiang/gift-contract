import os
from blockfrost import ApiUrls
from pycardano import (
    BlockFrostChainContext,
    PaymentVerificationKey,
    PaymentSigningKey,
    Address,
    PlutusV3Script,
    plutus_script_hash,
    Network,
    TransactionBuilder,
    TransactionOutput,
    datum_hash,
)
from gift import WithdrawDatum

def get_env_val(key):
    val = os.environ.get(key)
    if not val:
        raise Exception(f"Environment variable {key} is not set!")
    return val

# --- CONFIGURATION ---
network = Network.TESTNET
chain_context = BlockFrostChainContext(
    project_id=get_env_val("BLOCKFROST_ID"),
    base_url=ApiUrls.preprod.value,
)

# 1. Load Giver Keys (The person sending funds)
giver_skey = PaymentSigningKey.load(get_env_val("GIVER_KEY_PATH"))
giver_vkey = PaymentVerificationKey.from_signing_key(giver_skey)
giver_address = Address(giver_vkey.hash(), network=network)

# 2. Load Taker Address (The recipient)
# We accept the raw address string (e.g. "addr_test1...")
# taker_addr_str = get_env_val("TAKER_ADDRESS")
taker_addr_str = "addr_test1vrexf99tw45k0pzyrqswa6jcac8lfq5zpguey8k75mrjc7qj89ek2"
taker_address = Address.from_primitive(taker_addr_str)

# --- CRITICAL STEP: Extract Hash from Address ---
# The address contains the Public Key Hash in its "payment_part".
# We need this hash (as bytes) to create the Datum.
taker_pkh_bytes = taker_address.payment_part.to_primitive()

print(f"Giver: {giver_address}")
print(f"Taker Address: {taker_address}")
print(f"Taker PubKeyHash (derived): {taker_pkh_bytes.hex()}")

# 3. Load Script
gift_script = PlutusV3Script.load("build/gift/script.plutus")
script_hash = plutus_script_hash(gift_script)
script_address = Address(script_hash, network=network)

# --- BUILD TRANSACTION ---
builder = TransactionBuilder(chain_context)
builder.add_input_address(giver_address)

# Create the Datum using the extracted Hash bytes
datum = WithdrawDatum(taker_pkh_bytes)

# Output: Script Address + 50 ADA + Datum Hash
builder.add_output(
    TransactionOutput(
        script_address,
        50000000,
        datum_hash=datum_hash(datum)
    )
)

# --- SIGN AND SUBMIT ---
signed_tx = builder.build_and_sign([giver_skey], giver_address)

print("Submitting Lock Transaction...")
chain_context.submit_tx(signed_tx.to_cbor_hex())
print(f"TxID: {signed_tx.id}")