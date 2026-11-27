# CareerAI Flutter App — Setup & Run Guide

## Prerequisites
Install Flutter SDK:  https://docs.flutter.dev/get-started/install/windows

## Run the app

```bash
# Step 1: Go to the Flutter project folder
cd career_ai_flutter

# Step 2: Fetch all packages
flutter pub get

# Step 3A: Run as Windows desktop app (recommended for demos)
flutter run -d windows

# Step 3B: Run on Android emulator
flutter run -d emulator-5554

# Step 3C: Run as Android APK on physical phone (USB)
flutter run -d your-device-id

# Step 3D: Build release APK to share
flutter build apk --release
# APK location: build/app/outputs/flutter-apk/app-release.apk
```

## Connecting to the FastAPI server

Open `lib/services/api_service.dart` and change `BASE_URL`:

| Run Target | BASE_URL value |
|---|---|
| Windows desktop | `http://127.0.0.1:8000` |
| Android emulator | `http://10.0.2.2:8000` |
| Real Android phone (same Wi-Fi) | `http://192.168.x.x:8000` (your laptop IP) |

> To find your laptop IP on Windows: run `ipconfig` and look for IPv4 Address
