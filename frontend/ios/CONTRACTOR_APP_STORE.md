# communiBetter iOS App Store handoff

This is a Capacitor iOS app. It wraps the production communiBetter website (built from `frontend/`) and talks to the live API. The App Store listing must stay on the **owner’s** Apple Developer team, not the contractor’s personal account.

## Owner does this first (not the contractor)

1. Enroll at [Apple Developer Program](https://developer.apple.com/programs/) ($99/year) as the business that owns communiBetter (WolfPack Management & Information Services, LLC / communiBetter).
2. In [App Store Connect](https://appstoreconnect.apple.com) → Users and Access, invite the contractor as **Admin** or **App Manager + Developer**.
3. Give the contractor:
   - This repository (or a zip of `frontend/`, including `ios/` and `android/`)
   - Confirmation they must sign and upload with **your** team: bundle ID `com.communibetter.app`
4. Keep the Apple ID, legal entity, banking, and tax forms in the owner’s name.

The contractor cannot publish under a friend’s personal Apple ID if the owner wants to keep the listing.

## Contractor machine

- Mac with **Apple silicon (M1 or newer)**
- Latest **Xcode** from the Mac App Store (must support current iOS SDK; App Store uploads require a current Xcode)
- Xcode command-line tools: `xcode-select --install`
- **Node.js 20+** (LTS)
- CocoaPods if Xcode asks for it: `sudo gem install cocoapods` then `pod repo update`

iPad and Windows cannot compile or upload this project.

## What you are shipping

| Item | Value |
|---|---|
| Display name | communiBetter |
| Bundle ID | `com.communibetter.app` |
| Version | 1.0 (bump for each store release) |
| Build | 1 (increment every upload) |
| API | `https://django-backend-460809694305.us-central1.run.app` |
| Privacy Policy | https://communibetter.com/privacy |
| Support / Contact | https://communibetter.com/contact |
| Marketing site | https://communibetter.com |

The iOS project is already generated at `frontend/ios/`. Icons and splash are in `frontend/ios/App/App/Assets.xcassets/`. Export compliance is already set: `ITSAppUsesNonExemptEncryption = false`.

This app **bundles** the website. A deploy to communibetter.com does **not** update App Store users. Each store release requires a new Mac build.

## Build and open in Xcode

From the repo:

```bash
cd frontend
npm install
npm run mobile:sync
npx cap open ios
```

`npm run mobile:sync` production-builds the web app (correct API URL) and copies it into `ios/`.

Always run `npm run mobile:sync` again after any web change, before archiving.

## Sign the app (Xcode)

1. Open `frontend/ios/App/App.xcworkspace` if CocoaPods created a workspace; otherwise `App.xcodeproj` (Capacitor 8 often uses the `.xcodeproj` plus SPM). Prefer whatever `npx cap open ios` opens.
2. Select the **App** target.
3. Signing & Capabilities:
   - Team = owner’s Apple Developer team
   - Bundle Identifier = `com.communibetter.app` (do not change)
   - Automatically manage signing = on
4. Select a generic iOS device or “Any iOS Device (arm64)” — not a simulator — for archive.

If signing fails, the contractor is not on the team yet, or the bundle ID is already used on another team.

## Test on a phone

1. Plug in an iPhone, trust the computer.
2. In Xcode, pick that device, press Run.
3. On the phone: Settings → General → VPN & Device Management → trust the developer app if prompted.

Confirm: home page loads, login works, community code search works, Streamers International hub opens.

## Upload to TestFlight

1. Xcode menu: **Product → Archive**.
2. Organizer → select the archive → **Distribute App** → **App Store Connect** → Upload.
3. Wait for processing (email + App Store Connect → Apps → communiBetter → TestFlight).
4. Answer export compliance if asked (encryption: HTTPS only; the plist already declares this).
5. Add the owner (and testers) as internal testers. First TestFlight build may need a short Beta App Review.

TestFlight is **not** the public App Store. Testers install via the TestFlight app.

## Create the App Store listing

In App Store Connect, create a new iOS app if none exists:

- Name: communiBetter
- Primary language: English (US)
- Bundle ID: `com.communibetter.app`
- SKU: `communibetter-ios` (any unique SKU)

Fill in:

**Description (draft, owner can edit)**  
communiBetter helps communities run meetings, surveys, and local organization hubs. Join with a community code, explore organizations, and participate on your phone.

**Keywords**  
community, civic, meetings, surveys, organizations, voting, local government

**Support URL**  
https://communibetter.com/contact

**Marketing URL**  
https://communibetter.com

**Privacy Policy URL**  
https://communibetter.com/privacy

**Category**  
Lifestyle or Productivity (owner’s choice)

**Age rating**  
Complete the questionnaire. This is not a kids’ app.

**Screenshots** (required)  
Capture on an iPhone using the simulator or device. Current requirement is typically 6.7" iPhone (e.g. iPhone 16 Pro Max) plus a second size if App Store Connect asks. Show: home/search, an organization hub, a meeting or survey. No lorem ipsum.

**App Review notes**  
This app is the official communiBetter client (Capacitor). It uses a bundled production build of communibetter.com and our API. Demo: open the app, enter STREAMER in the community code box, open Streamers International. Or create a free account at the home screen. Privacy policy: https://communibetter.com/privacy

**Review login**  
If review needs a logged-in account, the owner must provide a test username/password in Review Information.

## Submit for App Store review

1. App Store Connect → the 1.0 version → select the processed TestFlight build.
2. Complete all missing listing fields (yellow warnings).
3. Pricing: Free (unless the owner says otherwise).
4. **Add for Review** → **Submit to App Review**.

Apple review is separate from TestFlight. Approval can take 1–2 days, sometimes longer. Rejections are common for web-wrapper apps; if they cite guideline 4.2 (minimum functionality), reply that this is the official branded client with account login, community codes, meetings, surveys, and organization hubs—not a raw Safari bookmark.

Do not use `server.url` pointing at the live website for the store build. Keep the bundled `dist` from `npm run mobile:sync`.

## After it is live

For each update (monthly is fine):

```bash
cd frontend
npm install
npm run mobile:sync
npx cap open ios
```

In Xcode bump **Build** (integer) every upload. Bump **Version** (e.g. 1.1) for each public store release. Archive → upload → TestFlight check → submit that build for review.

Website-only deploys (Cloud Run) do **not** change the App Store binary.

## Android (optional, not App Store)

Play Store is a separate Google Play Developer account ($25). Same repo: `npm run mobile:android`. Bundle ID / applicationId is also `com.communibetter.app`. Do this only if the owner asks.

## Do not

- Change the bundle ID
- Publish under the contractor’s personal Apple Developer account
- Point the iOS WebView at a staging URL
- Skip Privacy Policy or Support URL
- Submit without at least one TestFlight install on a real iPhone
