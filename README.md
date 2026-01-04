# Cardano Gift Smart Contract (Opshin + PyCardano)

A simple "Gift" smart contract on the Cardano blockchain. This project demonstrates how to lock funds that can only be retrieved by a specific wallet address (PubKeyHash).

Built with **Python** using [Opshin](https://github.com/OpShin/opshin) for the contract and [PyCardano](https://github.com/Python-Cardano/pycardano) for off-chain interaction.

## Prerequisites

1.  **Python 3.8+**
2.  **Blockfrost API Key** for the Preprod testnet.
3.  **Cardano Wallet Keys** (Signing Key and Address).

## Installation

1.  **Clone the repository and set up a virtual environment:**
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

2.  **Install dependencies:**
    ```bash
    pip install opshin pycardano blockfrost-python python-dotenv
    ```

## Configuration

1.  Create a `.env` file based on the example:
    ```bash
    cp .env_example .env
    ```
2.  Edit `.env` and fill in your details:
    * `BLOCKFROST_ID`: Your project ID from Blockfrost.
    * `GIVER_KEY_PATH`: Path to the `.skey` file of the sender.
    * `TAKER_ADDRESS`: String address of the receiver (e.g., `addr_test1...`).
    * `TAKER_KEY_PATH`: Path to the `.skey` file of the receiver (only needed for unlocking).

## Usage

### 1. Compile the Contract
Before interacting with the chain, compile the Python contract into Plutus bytecode.

```bash
opshin build gift.py

```

*This creates a `build/gift` directory containing `script.plutus`.*

### 2. Lock Funds (The Giver)

Send ADA to the contract, locking it for the Taker specified in your `.env`.

```bash
python3 lock.py

```

*Wait ~20-60 seconds for the transaction to be confirmed on-chain.*

### 3. Unlock Funds (The Taker)

Retrieve the ADA from the contract using the Taker's signing key.

```bash
python3 unlock.py

```

## Project Structure

* `gift.py`: The smart contract logic (written in valid Python).
* `lock.py`: Off-chain script to send funds to the contract.
* `unlock.py`: Off-chain script to redeem funds.
* `build/`: Generated Plutus artifacts.
