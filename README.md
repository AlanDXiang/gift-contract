# Cardano Vesting Smart Contract (Opshin + PyCardano)

A time-locked **Vesting** smart contract on the Cardano blockchain. This project demonstrates how to lock funds that can only be retrieved by a specific wallet address **after** a specific deadline has passed.

Built with **Python** using:
* [Opshin](https://github.com/OpShin/opshin): For writing the on-chain validation logic in Python.
* [PyCardano](https://github.com/Python-Cardano/pycardano): For building off-chain transactions (TxBuilder) and interacting with Blockfrost.

## Features

* **Time-Lock Enforcement:** Funds are locked until a specific timestamp (POSIX time).
* **Signature Verification:** Only the specified beneficiary (PubKeyHash) can claim the funds.
* **Inline Datums:** Uses CIP-32 Inline Datums for full transparency and easier data retrieval.
* **Validity Intervals:** Demonstrates how to handle slot-based validity ranges in Cardano transactions.

## Prerequisites

1.  **Python 3.8+**
2.  **Blockfrost API Key** for the Preprod testnet.
3.  **Cardano Wallet Keys** (Signing Key and Address) for both a **Giver** and a **Taker**.

## Installation

1.  **Clone the repository and set up a virtual environment:**
    ```bash
    python3 -m venv venv
    source venv/bin/activate  # Windows: venv\Scripts\activate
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
    * `TAKER_KEY_PATH`: Path to the `.skey` file of the receiver (required for unlocking).

## Usage

### 1. Compile the Contract
Before interacting with the chain, compile the Python contract into Plutus bytecode.

```bash
opshin build gift.py

```

*This creates a `build/gift` directory containing `script.plutus`.*

### 2. Lock Funds (The Giver)

Open `lock.py` and set your desired `wait_minutes` (default is 5 minutes). Then run:

```bash
python3 lock.py

```

* Calculates the unlock deadline (Current Time + Wait Time).
* Sends ADA to the script address with an **Inline Datum** containing the deadline and beneficiary hash.

### 3. Unlock Funds (The Taker)

Run the unlock script to check if funds are available.

```bash
python3 unlock.py

```

* **If the deadline has NOT passed:** The script will detect the UTxO but inform you how many seconds are left. It will not submit a transaction.
* **If the deadline HAS passed:** The script will:
1. Validate the deadline against the system time.
2. Construct a transaction with a valid **Time-to-Live (TTL)** range.
3. Submit the transaction to claim the funds.



## Project Structure

* `gift.py`: The Smart Contract. Defines the `WithdrawDatum` and checks `validity_range` vs `deadline`.
* `lock.py`: Off-chain script. Calculates the deadline, wraps it in a Datum, and locks funds.
* `unlock.py`: Off-chain script. Finds the UTxO, checks the time, sets the slot validity range, and redeems funds.
* `build/`: Generated Plutus artifacts.
