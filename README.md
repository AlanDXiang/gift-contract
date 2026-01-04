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
2.  Edit `.env` and fill in your:
    * `BLOCKFROST_ID`
    * `GIVER_KEY_PATH` (Path to the .skey file of the sender)
    * `TAKER_ADDRESS` (String address of the receiver)
    * `TAKER_KEY_PATH` (Path to the .skey file of the receiver)

## Usage

### 1. Compile the Contract
Before interacting with the chain, compile the Python contract into Plutus bytecode.

```bash
opshin build gift.py