import json
import time
import re 

from decimal import Decimal
from datetime import datetime, timedelta, timezone

import requests


# ============================================================
# USER CONFIG
# ============================================================

SOURCE_ADDRESS = None

DESTINATION_ADDRESS = None

# Swap할 Source Token 금액
AMOUNT = None

def select_amount(decimals, symbol):

    while True:

        raw_amount = input(
            f"스왑할 {symbol} 금액을 입력하세요 "
            f"(소수점 이하 최대 {decimals}자리): "
        ).strip()

        # 숫자 형식 검사
        if not re.fullmatch(
            r"[0-9]+(?:\.[0-9]+)?",
            raw_amount
        ):
            print("올바른 양의 숫자를 입력하세요.")
            continue

        # 토큰별 소수점 자릿수 검사
        if "." in raw_amount:

            decimal_places = len(
                raw_amount.split(".")[1]
            )

            if decimal_places > decimals:

                print(
                    f"{symbol}은 소수점 이하 "
                    f"최대 {decimals}자리까지 지원합니다."
                )

                continue

        amount = Decimal(raw_amount)

        if amount <= 0:

            print("스왑 금액은 0보다 커야 합니다.")
            continue

        return amount
 
# ============================================================
# ★★★★★ PARTNER JWT ★★★★★
# ============================================================

# Partner Portal
# → API Keys
# → Distribution Channel
# 에서 발급받은 JWT를 아래 따옴표 안에 넣으세요.

PARTNER_JWT = "여기에_발급받은_JWT_입력"


# ============================================================
# CONSTANTS
# ============================================================

ONE_CLICK_API_URL = "https://1click.chaindefuser.com/v0"

CHAIN_ALIASES = {
    "ethereum": "eth",
    "arbitrum": "arb",
    "solana": "sol",
    "bitcoin": "btc",
    "polygon": "pol",
    "optimism": "op",
    "avalanche": "avax",
    "bnb": "bsc",
    "bnb smart chain": "bsc",
    "binance smart chain": "bsc",
    "ripple": "xrp"
}

# 실행하면서 결정됨
MODE = None
RUN_PREFIX = None


# ============================================================
# 0. MODE SELECT
# ============================================================

def select_mode():

    print()
    print("=" * 65)
    print("NEAR INTENTS 1CLICK API EXPERIMENT")
    print("=" * 65)

    print("1. Public")
    print("2. Confidential - Basic")
    print("3. Confidential - Advanced")

    print("=" * 65)

    while True:

        choice = input(
            "실험 모드를 선택하세요 (1/2/3): "
        ).strip()

        if choice == "1":
            return "public"

        elif choice == "2":
            return "basic"

        elif choice == "3":
            return "advanced"

        else:
            print("1, 2, 3 중 하나를 입력하세요.")


# ============================================================
# HEADER
# ============================================================

def get_headers():

    headers = {
        "Content-Type": "application/json"
    }

    if PARTNER_JWT:
        headers["X-API-Key"] = PARTNER_JWT

    return headers


# ============================================================
# UTIL
# ============================================================

def save_json(filename, data):

    with open(
        filename,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            data,
            f,
            indent=2,
            ensure_ascii=False
        )


def request_json(
    method,
    url,
    **kwargs
):

    print()
    print("[HTTP REQUEST]")
    print(method, url)

    response = requests.request(
        method,
        url,
        timeout=30,
        **kwargs
    )

    print(
        "HTTP status:",
        response.status_code
    )

    if not response.ok:

        print()
        print("=" * 65)
        print("HTTP ERROR")
        print("=" * 65)

        try:

            print(
                json.dumps(
                    response.json(),
                    indent=2,
                    ensure_ascii=False
                )
            )

        except Exception:

            print(
                response.text
            )

        print("=" * 65)

        response.raise_for_status()

    try:

        return response.json()

    except Exception:

        raise RuntimeError(
            "API response is not JSON:\n"
            + response.text
        )

def format_units(value, decimals):

    if value is None:
        return "UNKNOWN"

    digits = str(value).zfill(decimals + 1)

    if decimals == 0:
        return digits

    return (
        digits[:-decimals]
        + "."
        + digits[-decimals:]
    )

# ============================================================
# CONFIG CHECK
# ============================================================

def check_config(origin):

    if not PARTNER_JWT:

        raise RuntimeError(
            "\nPARTNER_JWT가 비어 있습니다.\n"
            "Partner Portal에서 발급받은 "
            "Distribution Channel JWT를 입력하세요."
        )

    if PARTNER_JWT.startswith(
        "여기에_"
    ):

        raise RuntimeError(
            "\nPARTNER_JWT가 아직 기본값입니다.\n"
            "실제 JWT를 입력하세요."
        )

    print()
    print("=" * 65)
    print("CONFIGURATION")
    print("=" * 65)

    print(
        "Mode            :",
        MODE
    )

    print(
        "Input Amount    :",
        AMOUNT,
        origin["symbol"]
    )

    print(
        "Source          :",
        SOURCE_ADDRESS
    )

    print(
        "Destination     :",
        DESTINATION_ADDRESS
    )

    print(
        "Partner JWT     : YES"
    )

    # JWT 실제 내용은 출력하지 않음
    print(
        "JWT length      :",
        len(PARTNER_JWT)
    )

    print("=" * 65)


# ============================================================
# 1. GET SUPPORTED TOKENS
# ============================================================

def get_tokens():

    print()
    print("[1] Fetching supported tokens...")

    tokens = request_json(
        "GET",
        f"{ONE_CLICK_API_URL}/tokens"
    )

    return tokens

def print_choices(title, items, columns=4):
    """지원 항목을 번호와 함께 여러 열로 표시합니다."""
    print(f"\n{title} ({len(items)}개)")
    labels = [f"{i}. {item}" for i, item in enumerate(items, 1)]
    width = max((len(label) for label in labels), default=0) + 3
    # 긴 토큰 이름이 있어도 터미널에서 너무 넓어지지 않도록 조정
    columns = max(1, min(columns, 80 // max(width, 1)))
    for offset in range(0, len(labels), columns):
        print("".join(label.ljust(width) for label in labels[offset:offset + columns]).rstrip())
    print()


def menu_value(raw, items):
    """번호가 입력되면 목록 항목을 반환하고, 이름은 그대로 반환합니다."""
    if raw.isascii() and raw.isdigit():
        try:
            index = int(raw)
        except ValueError:
            return None
        return items[index - 1] if 1 <= index <= len(items) else None
    return raw

def select_token(tokens, direction):

    supported_chains = sorted({
        token["blockchain"].lower()
        for token in tokens
    })
    if not supported_chains:
        raise RuntimeError("1Click API에서 지원 체인 목록을 받지 못했습니다.")

    print()
    print("=" * 65)
    print(f"{direction} TOKEN SELECT")
    print("=" * 65)

    while True:
        # 1. 실제 API 응답에 포함된 체인 목록을 입력 전에 표시
        print_choices("Supported Blockchains", supported_chains)
        raw_chain = input("Blockchain (이름 또는 번호): ").strip().lower()
        chain = menu_value(raw_chain, supported_chains)

        if chain is not None and chain not in supported_chains:
            chain = CHAIN_ALIASES.get(chain, chain)

        if chain not in supported_chains:
            print("지원하지 않는 Blockchain입니다. 다시 선택하세요.")
            continue

        # 2. 선택한 체인의 토큰만 표시 (같은 symbol은 한 번만 표시)
        chain_tokens = [
            token for token in tokens
            if token["blockchain"].lower() == chain
        ]
        available_tokens = sorted({token["symbol"].upper() for token in chain_tokens})

        while True:
            print_choices(f"Available Tokens on {chain}", available_tokens)
            raw_symbol = input("Token Symbol (이름 또는 번호, 뒤로: 0): ").strip().upper()

            if raw_symbol == "0":
                break

            symbol = menu_value(raw_symbol, available_tokens)
            matches = [
                token for token in chain_tokens
                if token["symbol"].upper() == symbol
            ]

            if not matches:
                print(f"{chain}에서 해당 토큰을 찾을 수 없습니다. 다시 선택하세요.")
                continue

            if len(matches) == 1:
                selected = matches[0]
            else:
                # 같은 symbol이 여러 assetId에 대응할 때 임의로 선택하지 않음
                print("여러 개의 토큰이 검색되었습니다.")
                for i, token in enumerate(matches, 1):
                    print(f"\n{i}. {token['symbol']}")
                    print("Asset ID:", token["assetId"])
                    print("Contract:", token.get("contractAddress") or "Native")

                while True:
                    choice = input("토큰 번호를 선택하세요 (뒤로: 0): ").strip()
                    if choice == "0":
                        selected = None
                        break
                    if choice.isascii() and choice.isdigit():
                        try:
                            index = int(choice)
                        except ValueError:
                            index = 0
                        if 1 <= index <= len(matches):
                            selected = matches[index - 1]
                            break
                    print("올바른 번호를 입력하세요.")
                if selected is None:
                    continue

            print()
            print("[TOKEN FOUND]")
            print("Blockchain :", selected["blockchain"])
            print("Symbol     :", selected["symbol"])
            print("Decimals   :", selected["decimals"])
            print("Asset ID   :", selected["assetId"])
            return selected

    
# ============================================================
# 2. CREATE QUOTE
# ============================================================

def create_quote(
    origin,
    destination
):

    decimals = origin["decimals"]

    whole, _, fraction = format(
        AMOUNT, "f"
    ).partition(".")

    amount_smallest = int(
        whole + fraction.ljust(decimals, "0")
    )

    deadline = (
        datetime.now(
            timezone.utc
        )
        + timedelta(
            minutes=15
        )
    ).isoformat(
        timespec="milliseconds"
    ).replace(
        "+00:00",
        "Z"
    )

    payload = {

        # 항상 실제 실행 Quote 생성
        "dry":
            False,

        # ----------------------------------------------------
        # SWAP
        # ----------------------------------------------------

        "swapType":
            "EXACT_INPUT",

        # 100 basis points = 1%
        "slippageTolerance":
            100,

        # ----------------------------------------------------
        # ORIGIN
        # ----------------------------------------------------

        "originAsset":
            origin["assetId"],

        "depositType":
            "ORIGIN_CHAIN",

        # ----------------------------------------------------
        # DESTINATION
        # ----------------------------------------------------

        "destinationAsset":
            destination["assetId"],

        # ----------------------------------------------------
        # AMOUNT
        # ----------------------------------------------------

        "amount":
            str(amount_smallest),

        # ----------------------------------------------------
        # REFUND
        # ----------------------------------------------------

        "refundTo":
            SOURCE_ADDRESS,

        "refundType":
            "ORIGIN_CHAIN",

        # ----------------------------------------------------
        # RECIPIENT
        # ----------------------------------------------------

        "recipient":
            DESTINATION_ADDRESS,

        "recipientType":
            "DESTINATION_CHAIN",

        # ----------------------------------------------------
        # MODE
        #
        # public
        # basic
        # advanced
        # ----------------------------------------------------

        "confidentiality":
            MODE,

        # ----------------------------------------------------
        # DEADLINE
        # ----------------------------------------------------

        "deadline":
            deadline
    }

    print()
    print("=" * 65)
    print("[2] QUOTE REQUEST")
    print("=" * 65)

    print(
        json.dumps(
            payload,
            indent=2,
            ensure_ascii=False
        )
    )

    print("=" * 65)

    result = request_json(
        "POST",
        f"{ONE_CLICK_API_URL}/quote",
        headers=get_headers(),
        json=payload
    )

    save_json(
        f"{RUN_PREFIX}_quote.json",
        result
    )

    return result


# ============================================================
# 3. EXTRACT QUOTE
# ============================================================

def extract_quote(
    result
):

    if "quote" in result:

        return result[
            "quote"
        ]

    if "depositAddress" in result:

        return result

    raise RuntimeError(
        "Could not find quote object "
        "in API response."
    )


# ============================================================
# 4. SUBMIT DEPOSIT TX HASH
# ============================================================

def submit_tx_hash(
    deposit_address,
    tx_hash
):

    payload = {

        "depositAddress":
            deposit_address,

        "txHash":
            tx_hash
    }

    print()
    print(
        "[3] Submitting deposit TX hash..."
    )

    try:

        result = request_json(
            "POST",
            f"{ONE_CLICK_API_URL}/deposit/submit",
            headers=get_headers(),
            json=payload
        )

        save_json(
            f"{RUN_PREFIX}_deposit_submit.json",
            result
        )

        print()
        print(
            "Deposit TX submitted successfully."
        )

        print(
            json.dumps(
                result,
                indent=2,
                ensure_ascii=False
            )
        )

    except Exception as e:

        print()
        print(
            "Could not submit TX hash."
        )

        print(
            "deposit/submit은 optional입니다."
        )

        print(
            "Status monitoring은 계속 진행합니다."
        )

        print(
            "Error:",
            e
        )


# ============================================================
# 5. GET STATUS
# ============================================================

def get_status(
    deposit_address
):

    return request_json(
        "GET",
        f"{ONE_CLICK_API_URL}/status",
        headers=get_headers(),
        params={
            "depositAddress":
                deposit_address
        }
    )


# ============================================================
# 6. MONITOR SWAP
# ============================================================

def monitor(
    deposit_address
):

    print()
    print("=" * 65)
    print("[4] MONITORING SWAP")
    print("=" * 65)

    terminal_status = {

        "SUCCESS",
        "FAILED",
        "REFUNDED"
    }

    history = []

    previous_status = None

    while True:

        result = get_status(
            deposit_address
        )

        status = result.get(
            "status",
            "UNKNOWN"
        )

        now = datetime.now(
            timezone.utc
        ).isoformat()

        if status != previous_status:

            print()
            print(
                now,
                "STATUS:",
                status
            )

            previous_status = status

        else:

            print(
                now,
                status
            )

        history.append({

            "observedAt":
                now,

            "status":
                status,

            "response":
                result
        })

        save_json(
            f"{RUN_PREFIX}_status_history.json",
            history
        )

        if status in terminal_status:

            save_json(
                f"{RUN_PREFIX}_final.json",
                result
            )

            print()
            print("=" * 65)
            print("FINAL RESULT")
            print("=" * 65)

            print(
                json.dumps(
                    result,
                    indent=2,
                    ensure_ascii=False
                )
            )

            print("=" * 65)

            return result

        time.sleep(5)


# ============================================================
# 7. DISPLAY QUOTE
# ============================================================

def display_quote(
    quote
):

    print()
    print("=" * 65)
    print("QUOTE RECEIVED")
    print("=" * 65)

    print(
        json.dumps(
            quote,
            indent=2,
            ensure_ascii=False
        )
    )

    print("=" * 65)


# ============================================================
# MAIN
# ============================================================

def main():

    global MODE
    global RUN_PREFIX
    global AMOUNT
    global SOURCE_ADDRESS
    global DESTINATION_ADDRESS

    # --------------------------------------------------------
    # 1. Get supported tokens
    # --------------------------------------------------------

    tokens = get_tokens()

    # --------------------------------------------------------
    # 2. Select source token
    # --------------------------------------------------------

    origin = select_token(tokens, "SOURCE")
    
    # --------------------------------------------------------
    # 3. Select destination token
    # --------------------------------------------------------

    destination = select_token(tokens, "DESTINATION")

    # --------------------------------------------------------
    # 4. AMOUNT INPUT 
    # --------------------------------------------------------

    AMOUNT = select_amount(
        origin["decimals"], 
        origin["symbol"]
    )

    # --------------------------------------------------------
    # 5. MODE SELECT
    # --------------------------------------------------------

    MODE = select_mode()

    # --------------------------------------------------------
    # WALLET ADDRESS
    # --------------------------------------------------------

    SOURCE_ADDRESS = ""

    while not SOURCE_ADDRESS:

        SOURCE_ADDRESS = input(
            f"{origin['blockchain']} Refund Address: "
        ).strip()


    DESTINATION_ADDRESS = ""

    while not DESTINATION_ADDRESS:

        DESTINATION_ADDRESS = input(
            f"{destination['blockchain']} Recipient Address: "
        ).strip()

    # --------------------------------------------------------
    # 7. RESULT FILE PREFIX
    # --------------------------------------------------------

    run_time = datetime.now(
        timezone.utc
    ).strftime(
        "%Y%m%d_%H%M%S"
    )

    RUN_PREFIX = f"{run_time}_{MODE}"

    save_json(
        f"{RUN_PREFIX}_token.json",
        tokens
    )

    # --------------------------------------------------------
    # 8. CONFIG CHECK
    # --------------------------------------------------------

    check_config(origin)

    # --------------------------------------------------------
    # 9. DISPLAY ASSETS
    # --------------------------------------------------------

    print()
    print("=" * 65)
    print("ASSETS")
    print("=" * 65)

    print("\nINPUT")
    print(
        json.dumps(
            origin,
            indent=2,
            ensure_ascii=False
        )
    )

    print("\nOUTPUT")
    print(
        json.dumps(
            destination,
            indent=2,
            ensure_ascii=False
        )
    )

    # --------------------------------------------------------
    # 10. CREATE QUOTE
    # --------------------------------------------------------

    result = create_quote(
        origin,
        destination
    )

    quote = extract_quote(
        result
    )

    display_quote(
        quote
    )

    # --------------------------------------------------------
    # 6. QUOTE DATA
    # --------------------------------------------------------

    deposit_address = quote.get(
        "depositAddress"
    )

    if not deposit_address:

        raise RuntimeError(
            "Quote response에 "
            "depositAddress가 없습니다."
        )

    amount_in = quote.get("amountInFormatted") or format_units(
        quote.get("amountIn"),
        origin["decimals"]
    )
    

    amount_out = quote.get("amountOutFormatted") or format_units(
        quote.get("amountOut"),
        destination["decimals"]
    )
    

    deadline = quote.get(
        "deadline",
        "UNKNOWN"
    )

    deposit_memo = quote.get(
        "depositMemo"
    )

    # --------------------------------------------------------
    # 7. DISPLAY DEPOSIT INFO
    # --------------------------------------------------------

    print()
    print("=" * 65)
    print("SEND USING YOUR WALLET")
    print("=" * 65)

    print(
        "Network       : ",
        origin["blockchain"]
    )

    print(
        "Token         : ",
        origin["symbol"]
    )

    print(
        "Amount        :",
        amount_in,
        origin["symbol"]
    )

    print(
        "Send to       :",
        deposit_address
    )

    if deposit_memo:

        print(
            "Deposit Memo  :",
            deposit_memo
        )

    print(
        "Expected out  :",
        amount_out,
        destination["symbol"]
    )

    print(
        "Destination   :",
        destination["blockchain"],
    )

    print(
        "Mode          :",
        MODE
    )

    print(
        "Deadline      :",
        deadline
    )

    print("=" * 65)

    # --------------------------------------------------------
    # 8. WALLET DEPOSIT
    # --------------------------------------------------------

    print()
    print(
        f"지갑에서 위 depositAddress로 "
        f"{origin['blockchain']}의 "
        f"{origin['symbol']}을 전송하세요."
    )

    print()
    print(
        f"전송 완료 후 {origin['blockchain']} "
        "TX hash를 붙여넣으세요."
    )

    tx_hash = input(
        f"\n{origin['blockchain']} TX hash (Enter to skip): "
    ).strip()

    # --------------------------------------------------------
    # 9. OPTIONAL SUBMIT
    # --------------------------------------------------------

    if tx_hash:

        submit_tx_hash(
            deposit_address,
            tx_hash
        )

    else:

        print()
        print(
            "TX hash 제출을 건너뜁니다."
        )

        print(
            "1Click이 deposit transaction을 "
            "자동으로 감지할 수 있습니다."
        )

    # --------------------------------------------------------
    # 10. MONITOR
    # --------------------------------------------------------

    monitor(
        deposit_address
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    main()