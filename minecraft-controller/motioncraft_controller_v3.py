
import json
import time
import uuid
import urllib.request
import urllib.error

from getpass import getpass
from mcrcon import MCRcon

# =====================================
# 1. MotionCraft 기본 설정
# =====================================

MOBIUS_URL = (
    "http://127.0.0.1:7579"
    "/Mobius/SOPHIE_DEMO/magic/la"
)

RCON_HOST = "127.0.0.1"
RCON_PORT = 25575

POLL_INTERVAL = 0.5

# Mobius 명령 -> Minecraft 플러그인 명령
MAGIC_COMMANDS = {
    "FIRE_RING": "firering",
    "WATER_WALL": "waterwall",
    "TNT_LAUNCH": "tntlaunch"
}


# =====================================
# 2. Mobius 최신 명령 조회
# =====================================

def get_latest_command():

    headers = {
        "X-M2M-RI": uuid.uuid4().hex,
        "X-M2M-Origin": "SOrigin",
        "Accept": "application/json"
    }

    request = urllib.request.Request(
        MOBIUS_URL,
        headers=headers
    )

    with urllib.request.urlopen(
        request, timeout=4
    ) as response:

        data = json.load(response)

    return data["m2m:cin"]


# =====================================
# 3. Minecraft RCON 명령 실행
# =====================================

def execute_magic(command, password):

    minecraft_command = MAGIC_COMMANDS.get(
        command
    )

    if minecraft_command is None:
        print(
            f"[WARNING] 알 수 없는 명령: {command}",
            flush=True
        )
        return

    print(
        f"[MAGIC] {command} 실행 요청",
        flush=True
    )

    with MCRcon(
        RCON_HOST,
        password,
        port=RCON_PORT
    ) as rcon:

        response = rcon.command(
            minecraft_command
        )

    print(
        f"[RCON] {minecraft_command}: {response}",
        flush=True
    )


# =====================================
# 4. 시스템 연결
# =====================================

print("================================")
print("MotionCraft Controller V3")
print("================================")
print("FIRE_RING  -> /firering")
print("WATER_WALL -> /waterwall")
print("TNT_LAUNCH -> /tntlaunch")
print("================================")

password = getpass(
    "Minecraft RCON 비밀번호: "
)

# RCON 연결 확인
with MCRcon(
    RCON_HOST,
    password,
    port=RCON_PORT
) as rcon:

    print("[RCON] 연결 성공", flush=True)

    print(
        "[RCON] " + rcon.command("list"),
        flush=True
    )

# 기존 Mobius 명령 무시
try:
    latest = get_latest_command()

    last_id = latest["ri"]

    print(
        "[Mobius] 연결 성공",
        flush=True
    )

except urllib.error.HTTPError as error:
    if error.code == 404:
        last_id = None
        print("[Mobius] 저장된 명령 없음")
    else:
        raise

print("[INFO] 이전 명령은 실행하지 않습니다.")
print("[INFO] 세 가지 마법 명령 대기 중...")


# =====================================
# 5. Mobius 명령 감시 및 실행
# =====================================

try:
    while True:

        try:
            latest = get_latest_command()

            command_id = latest["ri"]
            command = str(
                latest.get("con", "")
            ).strip()

            if command_id != last_id:

                # 동일 명령 반복 실행 방지
                last_id = command_id

                print(
                    f"[RECEIVE] {command}",
                    flush=True
                )

                execute_magic(
                    command, password
                )

        except urllib.error.HTTPError as error:
            if error.code != 404:
                print(
                    f"[ERROR] Mobius HTTP: {error}",
                    flush=True
                )

        except Exception as error:
            print(
                f"[ERROR] {error}",
                flush=True
            )

        time.sleep(POLL_INTERVAL)

except KeyboardInterrupt:

    print(
        "\n[INFO] MotionCraft 종료",
        flush=True
    )

