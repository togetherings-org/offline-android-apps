# Changelog

## 0.3.0

- **A new name and address.** This is now Offline Android apps, and its page is at `/downloads/android`, no longer at
  `/app-store/`. "App Store" is the name of Apple's store, and these apps are only for Android. The mirror's address stays
  `/fdroid/repo`, so phones that added it don't need to change anything.
- The release's file, its folder on a server, and the web server's settings have the new name too: `offline-android-apps`. In
  the release, the page's folder is `downloads/android/`, and `kind` in `apps.json` is `offline-android-apps`. The README says
  how to take the old ones out.
- The page links to the server's other downloads, if it has a page for them
  ([offline-downloads](https://github.com/togetherings-org/offline-downloads)).

## 0.2.0

- The page is at `/app-store/`, no longer at `/apps/`, and its folder in the release is `app-store/`. The mirror's address stays
  the same, so phones that added it keep it.
- Four more apps: Kolibri, FairScan, Nextcloud, and DAVx⁵. The store is now about 600 MB. Kolibri isn't on F-Droid, so it's the
  file that its makers publish, and F-Droid can't update it. It's in `app-store/files/`.
- In `apps.json`, each file has a `path`, and `what` and `label` are in English and French.
- The page is in French too. It follows the phone's language, and a link at the top changes it.
- A server can choose the page's theme, light or dark (`setPageTheme`). Without that, the page is like the device, as before.
- The page says to join the Wi-Fi in the phone's settings and turn off mobile data before adding the server to F-Droid.

## 0.1.0

- A page of Android apps to install from a local server with no internet: F-Droid, LocalSend, and PaperKnife+.
- A mirror of the F-Droid store with only those apps, so the F-Droid app can update them from the server.
- Settings for nginx, and releases with everything in one file.
