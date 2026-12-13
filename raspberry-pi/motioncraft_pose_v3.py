
import cv2
import mediapipe as mp
import numpy as np
import time
import socket
import json
from pathlib import Path

# =====================================
# 1. MotionCraft Pose V3 설정
# =====================================

MODEL = "pose_landmarker_lite.task"

HOLD_SECONDS = 1.0
COOLDOWN_SECONDS = 3.0
RELEASE_SECONDS = 0.5
GRACE_SECONDS = 0.2

MIN_VISIBILITY = 0.35
MIN_SHOULDER_WIDTH = 0.10
DEBUG_INTERVAL = 0.5

# &Cube 통신
NCUBE_HOST = "127.0.0.1"
NCUBE_PORT = 3105
MAGIC_CONTAINER = "magic"

# MediaPipe 관절 번호
LS, RS = 11, 12
LE, RE = 13, 14
LW, RW = 15, 16

ARM_CONNECTIONS = [
    (LS, RS),
    (LS, LE), (LE, LW),
    (RS, RE), (RE, RW)
]

if not Path(MODEL).is_file():
    raise FileNotFoundError(MODEL)


# =====================================
# 2. &Cube 명령 전송
# =====================================

def send_magic(command):
    message = {
        "ctname": MAGIC_CONTAINER,
        "con": command
    }

    payload = (
        json.dumps(message) + "<EOF>"
    ).encode("utf-8")

    try:
        with socket.create_connection(
            (NCUBE_HOST, NCUBE_PORT),
            timeout=2
        ) as sock:
            sock.sendall(payload)

        print(
            f"[SEND] {command} -> &Cube",
            flush=True
        )
        return True

    except OSError as error:
        print(
            f"[ERROR] &Cube 전송 실패: {error}",
            flush=True
        )
        return False


# =====================================
# 3. 세 가지 자세 분류
# =====================================

def classify_pose(pose):
    joints = [LS, RS, LE, RE, LW, RW]

    visibility = min(
        pose[i].visibility for i in joints
    )

    if visibility < MIN_VISIBILITY:
        return None, visibility

    ls, rs = pose[LS], pose[RS]
    le, re = pose[LE], pose[RE]
    lw, rw = pose[LW], pose[RW]

    shoulder_width = abs(ls.x - rs.x)

    if shoulder_width < MIN_SHOULDER_WIDTH:
        return None, visibility

    middle_x = (ls.x + rs.x) / 2
    shoulder_y = (ls.y + rs.y) / 2

    left_side = 1 if ls.x > rs.x else -1
    right_side = -left_side

    # A. 양팔 머리 위 -> TNT_LAUNCH
    left_up = (
        lw.y < ls.y - 0.60 * shoulder_width
        and le.y < ls.y - 0.05 * shoulder_width
    )

    right_up = (
        rw.y < rs.y - 0.60 * shoulder_width
        and re.y < rs.y - 0.05 * shoulder_width
    )

    if left_up and right_up:
        return "TNT_LAUNCH", visibility

    # B. 양팔 X자 교차 -> WATER_WALL
    left_cross = (
        (lw.x - middle_x) * left_side
        < -0.04 * shoulder_width
    )

    right_cross = (
        (rw.x - middle_x) * right_side
        < -0.04 * shoulder_width
    )

    left_chest = (
        shoulder_y - 0.20 * shoulder_width
        <= lw.y
        <= shoulder_y + 1.50 * shoulder_width
    )

    right_chest = (
        shoulder_y - 0.20 * shoulder_width
        <= rw.y
        <= shoulder_y + 1.50 * shoulder_width
    )

    if (
        left_cross and right_cross
        and left_chest and right_chest
    ):
        return "WATER_WALL", visibility

    # C. 양팔 수평 -> FIRE_RING
    left_extended = (
        (lw.x - ls.x) * left_side
        >= 0.65 * shoulder_width
        and
        (le.x - ls.x) * left_side
        >= 0.20 * shoulder_width
    )

    right_extended = (
        (rw.x - rs.x) * right_side
        >= 0.65 * shoulder_width
        and
        (re.x - rs.x) * right_side
        >= 0.20 * shoulder_width
    )

    left_level = (
        abs(lw.y - ls.y)
        <= 0.40 * shoulder_width
        and
        abs(le.y - ls.y)
        <= 0.40 * shoulder_width
    )

    right_level = (
        abs(rw.y - rs.y)
        <= 0.40 * shoulder_width
        and
        abs(re.y - rs.y)
        <= 0.40 * shoulder_width
    )

    if (
        left_extended and right_extended
        and left_level and right_level
    ):
        return "FIRE_RING", visibility

    return None, visibility


# =====================================
# 4. MediaPipe 초기화
# =====================================

options = mp.tasks.vision.PoseLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(
        model_asset_path=MODEL
    ),
    running_mode=mp.tasks.vision.RunningMode.VIDEO,
    num_poses=1
)


# =====================================
# 5. 웹캠 설정
# =====================================

cap = cv2.VideoCapture(0, cv2.CAP_V4L2)

if not cap.isOpened():
    raise RuntimeError("웹캠 연결 실패")

cap.set(
    cv2.CAP_PROP_FOURCC,
    cv2.VideoWriter_fourcc(*"MJPG")
)

cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)


# =====================================
# 6. 상태 변수
# =====================================

candidate = None
hold_start = None
last_seen = 0.0

armed = True
neutral_since = None
cooldown_until = 0.0

start_time = time.monotonic()
last_timestamp = -1
last_debug = 0.0

print("================================")
print("MotionCraft - Pose V3 + Mobius")
print("================================")
print("T-POSE  -> FIRE_RING")
print("X-POSE  -> WATER_WALL")
print("ARMS UP -> TNT_LAUNCH")
print(f"&Cube: {NCUBE_HOST}:{NCUBE_PORT}")
print("종료: Q 또는 Ctrl+C", flush=True)


# =====================================
# 7. 실시간 자세 인식
# =====================================

try:
    with mp.tasks.vision.PoseLandmarker.create_from_options(
        options
    ) as detector:

        while True:
            ret, frame = cap.read()

            if not ret:
                print("[ERROR] 프레임 읽기 실패")
                break

            frame = cv2.flip(frame, 1)
            small = cv2.resize(frame, (640, 360))

            rgb = cv2.cvtColor(
                small, cv2.COLOR_BGR2RGB
            )

            image = mp.Image(
                image_format=mp.ImageFormat.SRGB,
                data=np.ascontiguousarray(rgb)
            )

            timestamp = max(
                int(
                    (time.monotonic() - start_time) * 1000
                ),
                last_timestamp + 1
            )
            last_timestamp = timestamp

            result = detector.detect_for_video(
                image, timestamp
            )

            now = time.monotonic()
            pose = None
            raw_candidate = None
            visibility = 0.0

            if result.pose_landmarks:
                pose = result.pose_landmarks[0]

                raw_candidate, visibility = (
                    classify_pose(pose)
                )

            # 자세 인식 안정화
            if raw_candidate is not None:

                if raw_candidate != candidate:
                    candidate = raw_candidate
                    hold_start = now

                last_seen = now

            elif (
                candidate is not None
                and now - last_seen <= GRACE_SECONDS
            ):
                pass

            else:
                candidate = None
                hold_start = None

            status = "READY"

            # 발동 후 중복 인식 방지
            if not armed:
                hold_start = None

                if candidate is None:
                    if neutral_since is None:
                        neutral_since = now

                    if now - neutral_since >= RELEASE_SECONDS:
                        armed = True
                        neutral_since = None
                        status = "READY"
                    else:
                        status = "RESETTING"
                else:
                    neutral_since = None
                    status = "RETURN TO NEUTRAL"

            # 쿨타임
            elif now < cooldown_until:
                hold_start = None
                remaining = cooldown_until - now
                status = f"COOLDOWN {remaining:.1f}s"

            # 자세 유지 및 마법 전송
            elif candidate is not None:

                if hold_start is None:
                    hold_start = now

                held = now - hold_start

                if held >= HOLD_SECONDS:
                    command = candidate

                    print(
                        f"[MAGIC] {command} detected!",
                        flush=True
                    )

                    success = send_magic(command)

                    if success:
                        status = f"{command} SENT"
                    else:
                        status = "SEND FAILED"

                    cooldown_until = (
                        time.monotonic() + COOLDOWN_SECONDS
                    )

                    armed = False
                    neutral_since = None
                    hold_start = None

                else:
                    status = (
                        f"HOLD {candidate} "
                        f"{held:.1f}/{HOLD_SECONDS:.1f}s"
                    )

            # SSH 상태 출력
            if now - last_debug >= DEBUG_INTERVAL:
                print(
                    f"[DEBUG] "
                    f"Pose={candidate} "
                    f"Visibility={visibility:.2f} "
                    f"Status={status}",
                    flush=True
                )
                last_debug = now

            # Raspberry Pi 모니터 출력
            display = cv2.resize(frame, (960, 540))
            h, w = display.shape[:2]

            if pose is not None:
                for a, b in ARM_CONNECTIONS:
                    pa = (
                        int(pose[a].x * w),
                        int(pose[a].y * h)
                    )
                    pb = (
                        int(pose[b].x * w),
                        int(pose[b].y * h)
                    )

                    cv2.line(
                        display, pa, pb,
                        (0, 255, 0), 3
                    )

                for i in [LS, RS, LE, RE, LW, RW]:
                    p = pose[i]

                    cv2.circle(
                        display,
                        (
                            int(p.x * w),
                            int(p.y * h)
                        ),
                        6, (0, 255, 255), -1
                    )

            lines = [
                f"Pose: {candidate or 'NEUTRAL'}",
                f"Visibility: {visibility:.2f}",
                f"Status: {status}"
            ]

            for i, line in enumerate(lines):
                cv2.putText(
                    display,
                    line,
                    (20, 42 + i * 43),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.70,
                    (0, 255, 0), 2
                )

            cv2.imshow(
                "MotionCraft - Pose V3",
                display
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

except KeyboardInterrupt:
    print("\n[INFO] 사용자 종료")

finally:
    cap.release()
    cv2.destroyAllWindows()
    print("[INFO] 카메라 종료")
