# MotionCraft

### MediaPipe 기반 신체 자세 인식과 Minecraft를 연동한 AIoT 인터랙션 시스템

MotionCraft는 **Raspberry Pi 5**에서 카메라 영상의 신체 자세를 인식하고, 인식한 결과를 **oneM2M 기반 Mobius 서버**를 거쳐 **Minecraft(Spigot)** 속 마법 동작으로 연결하는 AIoT 프로젝트입니다.

실제 사용자의 자세를 게임 내 동작으로 변환하는 과정을 통해 **컴퓨터 비전, IoT 데이터 전달, 서버 연동, 실시간 상호작용**을 하나의 시스템으로 구현했습니다.

## 1. 주요 기능

| 인식 자세 | IoT 명령 | Minecraft 동작 |
|---|---|---|
| 양팔을 좌우로 뻗은 T-Pose | `FIRE_RING` | 화염 마법 실행 |
| 양팔을 X자로 교차 | `WATER_WALL` | 일시적인 물의 방벽 생성 |
| 양팔을 머리 위로 들어 올림 | `TNT_LAUNCH` | TNT 발사 및 폭발 효과 |

> 인식 조건과 효과의 세부 구현은 각 소스코드를 참고하세요.

## 2. 시스템 아키텍처

```text
[사용자 신체 동작]
       |
       v
[Raspberry Pi 5 + Camera]
[Python / MediaPipe 자세 인식]
       |
       v
[&Cube-Thyme]
       |
       v
[Mobius oneM2M Server]
[contentInstance 저장]
       |
       v
[MotionCraft Python Controller V3]
[최신 IoT 명령 조회 · 명령 매핑]
       |
       v
[Minecraft RCON]
       |
       v
[Spigot Server + Java Plugins]
       |
       v
[FIRE_RING / WATER_WALL / TNT_LAUNCH]
```

Mobius에 저장된 최신 명령은 별도의 리소스브라우저에서도 확인할 수 있습니다.

## 3. 프로젝트 디렉터리

```text
MotionCraft/
├── raspberry-pi/
│   └── motioncraft_pose_v3.py
├── minecraft-controller/
│   └── motioncraft_controller_v3.py
├── resource-browser/
│   └── motioncraft_resource_browser.py
├── spigot-plugins/
│   ├── MotionCraftFire/
│   │   ├── pom.xml
│   │   └── src/main/
│   │       ├── java/com/motioncraft/FireRingPlugin.java
│   │       └── resources/plugin.yml
│   └── MotionCraftWater/
│       ├── pom.xml
│       └── src/main/
│           ├── java/com/motioncraft/
│           │   ├── WaterWallPlugin.java
│           │   └── TNTLauncher.java
│           └── resources/plugin.yml
├── docs/
├── .gitignore
└── README.md
```

### 구성 요소별 역할

| 구성 요소 | 역할 |
|---|---|
| `raspberry-pi/` | MediaPipe 기반 자세 인식 및 IoT 명령 생성 |
| `minecraft-controller/` | Mobius 명령 조회, Minecraft RCON 명령 전달 |
| `resource-browser/` | Mobius 리소스와 최근 명령 확인 |
| `spigot-plugins/MotionCraftFire/` | 화염 마법 구현 |
| `spigot-plugins/MotionCraftWater/` | 물의 방벽 및 TNT 마법 구현 |
| `docs/` | 시스템 구성도, 실행 화면, 보고서 관련 자료 |

## 4. 개발 및 실행 환경

- **Edge Device:** Raspberry Pi 5
- **자세 인식:** Python, MediaPipe
- **IoT 연동:** &Cube-Thyme, Mobius (oneM2M)
- **명령 처리:** Python Controller V3
- **게임 서버:** Minecraft Java Edition, Spigot
- **서버 플러그인:** Java, Maven
- **명령 전달:** RCON

실행을 위해서는 Raspberry Pi의 카메라·Python 환경, &Cube-Thyme와 Mobius 연결, Minecraft Spigot 서버 및 각 Java 플러그인의 설정이 필요합니다. 버전과 환경별 설정값은 실제 실행 환경에 맞춰야 합니다.

## 5. 시스템 실행 흐름

1. Raspberry Pi에서 카메라와 자세 인식 프로그램을 실행합니다.
2. MediaPipe가 사용자 자세를 분석해 해당하는 마법 명령을 생성합니다.
3. 명령이 &Cube-Thyme를 통해 Mobius에 전달되어 저장됩니다.
4. MacBook의 Python Controller가 Mobius의 최신 명령을 조회합니다.
5. Controller가 RCON을 사용해 Minecraft 서버에 대응 명령을 전달합니다.
6. Spigot 플러그인이 게임 내 마법 효과를 실행합니다.
7. Resource Browser와 서버 로그에서 전달 결과를 확인합니다.

### RCON 비밀번호

`motioncraft_controller_v3.py`는 실행 중 `getpass()`로 RCON 비밀번호를 입력받습니다. **실제 비밀번호·인증정보·개인 환경설정은 GitHub에 업로드하지 않습니다.**

## 6. 구현 및 테스트 결과

프로젝트 개발 과정에서 다음 세 기능의 종단 간 연동을 확인했습니다.

- `FIRE_RING`: T-Pose 인식 → Mobius 명령 전달 → Minecraft 화염 마법 실행
- `WATER_WALL`: 양팔 교차 인식 → Mobius 명령 전달 → Minecraft 물의 방벽 생성
- `TNT_LAUNCH`: 양팔 올리기 인식 → Mobius 명령 전달 → Minecraft TNT 실행

세 기능 각각 3회씩, **총 9회 기능 시연 테스트에서 정상 동작을 확인**했습니다. 이 결과는 해당 시연 환경에서의 기능 검증이며, 전체 자세 인식 정확도나 장시간 운영 안정성을 의미하지는 않습니다.

## 7. 시연 영상 및 보고서

- **시연 영상:** 링크 추가 예정
- **최종 논문보고서:** 자료 추가 예정

## 8. 프로젝트 참고 사항

이 저장소에는 MotionCraft에서 작성한 주요 Python·Java 소스코드를 정리합니다. Minecraft 게임 데이터, Python 가상환경, 서버 비밀번호, 인증 토큰 및 외부 플랫폼의 전체 배포 파일은 포함하지 않습니다.

---

**MotionCraft — AIoT × Computer Vision × Minecraft**
